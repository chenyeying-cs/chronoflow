"""任务管理：增删改查、状态切换、批量操作。

时间区间筛选采用「重叠」语义：任务只要与 [start, end) 有交集即返回，
这样日历视图按视口范围拉数据时不会漏掉跨天任务。
"""

from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import case, func, or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.exceptions import ApiError, NotFoundError, success
from app.models.category import Category
from app.models.task import PRIORITIES, STATUSES, Task
from app.models.user import User
from app.schemas.task import (
    BatchDeleteIn,
    BatchUpdateIn,
    TaskCreate,
    TaskOut,
    TaskStatusUpdate,
    TaskUpdate,
)

router = APIRouter(prefix="/tasks", tags=["任务"])

# 优先级自定义排序：高 > 中 > 低
_PRIORITY_RANK = case(
    (Task.priority == "高", 1),
    (Task.priority == "中", 2),
    else_=3,
)

_SORTABLE = {
    "start_time": Task.start_time,
    "end_time": Task.end_time,
    "created_at": Task.created_at,
    "priority": _PRIORITY_RANK,
    "status": Task.status,
}


def _get_own_task(db: Session, user: User, task_id: int) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.user_id != user.id:
        raise NotFoundError("任务不存在")
    return task


def _ensure_category(db: Session, user: User, category_id: int | None) -> None:
    if category_id is None:
        return
    category = db.get(Category, category_id)
    if category is None or category.user_id != user.id:
        raise ApiError("所选分类不存在")


def _validate_filters(status_value: str | None, priority: str | None) -> None:
    if status_value and status_value not in STATUSES:
        raise ApiError(f"状态只能是 {'/'.join(STATUSES)}")
    if priority and priority not in PRIORITIES:
        raise ApiError(f"优先级只能是 {'/'.join(PRIORITIES)}")


@router.get("", summary="任务列表（支持区间、分类、状态、优先级、关键词筛选与排序）")
def list_tasks(
    start: datetime | None = Query(None, description="区间起点，返回与之重叠的任务"),
    end: datetime | None = Query(None, description="区间终点"),
    category_id: int | None = Query(None),
    status_value: str | None = Query(None, alias="status"),
    priority: str | None = Query(None),
    keyword: str | None = Query(None, max_length=100, description="标题或描述模糊搜索"),
    page: int = Query(1, ge=1),
    size: int = Query(100, ge=1, le=500),
    sort_by: str = Query("start_time"),
    order: str = Query("asc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _validate_filters(status_value, priority)
    if sort_by not in _SORTABLE:
        raise ApiError(f"排序字段只支持 {'/'.join(_SORTABLE)}")

    conditions = [Task.user_id == current_user.id]
    if start is not None:
        conditions.append(Task.end_time >= start)
    if end is not None:
        conditions.append(Task.start_time <= end)
    if category_id is not None:
        conditions.append(Task.category_id == category_id)
    if status_value:
        conditions.append(Task.status == status_value)
    if priority:
        conditions.append(Task.priority == priority)
    if keyword:
        like = f"%{keyword.strip()}%"
        conditions.append(or_(Task.title.like(like), Task.description.like(like)))

    total = db.scalar(select(func.count()).select_from(Task).where(*conditions)) or 0

    column = _SORTABLE[sort_by]
    stmt = (
        select(Task)
        .where(*conditions)
        .order_by(column.desc() if order == "desc" else column.asc(), Task.id.desc())
        .offset((page - 1) * size)
        .limit(size)
    )
    tasks = db.scalars(stmt).all()

    return success(
        {
            "total": total,
            "page": page,
            "size": size,
            "items": [TaskOut.model_validate(t).model_dump(mode="json") for t in tasks],
        }
    )


@router.post("", summary="新建任务", status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _ensure_category(db, current_user, payload.category_id)
    task = Task(user_id=current_user.id, **payload.model_dump())
    try:
        db.add(task)
        db.commit()
        db.refresh(task)
    except SQLAlchemyError as exc:
        db.rollback()
        raise ApiError(f"新建任务失败：{exc.__class__.__name__}", code=500)
    return success(TaskOut.model_validate(task).model_dump(mode="json"), "任务已创建")


@router.get("/{task_id}", summary="任务详情")
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _get_own_task(db, current_user, task_id)
    return success(TaskOut.model_validate(task).model_dump(mode="json"))


@router.put("/{task_id}", summary="编辑任务")
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _get_own_task(db, current_user, task_id)
    data = payload.model_dump(exclude_unset=True)

    if "category_id" in data:
        _ensure_category(db, current_user, data["category_id"])

    merged_start = data.get("start_time", task.start_time)
    merged_end = data.get("end_time", task.end_time)
    if merged_end < merged_start:
        raise ApiError("结束时间不能早于开始时间")

    if "title" in data:
        data["title"] = (data["title"] or "").strip()
        if not data["title"]:
            raise ApiError("任务标题不能为空")

    for field, value in data.items():
        setattr(task, field, value)

    try:
        db.commit()
        db.refresh(task)
    except SQLAlchemyError as exc:
        db.rollback()
        raise ApiError(f"保存失败：{exc.__class__.__name__}", code=500)

    return success(TaskOut.model_validate(task).model_dump(mode="json"), "任务已更新")


@router.patch("/{task_id}/status", summary="标记完成 / 取消完成")
def update_task_status(
    task_id: int,
    payload: TaskStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _get_own_task(db, current_user, task_id)
    task.status = payload.status
    db.commit()
    db.refresh(task)
    return success(TaskOut.model_validate(task).model_dump(mode="json"), "状态已更新")


@router.delete("/{task_id}", summary="删除任务")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _get_own_task(db, current_user, task_id)
    try:
        db.delete(task)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise ApiError(f"删除失败：{exc.__class__.__name__}", code=500)
    return success({"id": task_id}, "任务已删除")


@router.post("/batch-delete", summary="批量删除任务")
def batch_delete(
    payload: BatchDeleteIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tasks = db.scalars(
        select(Task).where(Task.user_id == current_user.id, Task.id.in_(payload.ids))
    ).all()
    if not tasks:
        raise NotFoundError("没有找到可删除的任务")
    for task in tasks:
        db.delete(task)
    db.commit()
    return success({"deleted": len(tasks)}, f"已删除 {len(tasks)} 条任务")


@router.patch("/batch-update", summary="批量修改分类 / 优先级 / 状态")
def batch_update(
    payload: BatchUpdateIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = payload.model_dump(exclude_unset=True, exclude_none=True)
    data.pop("ids", None)
    if not data:
        raise ApiError("请至少指定要修改的字段")
    if "category_id" in data:
        _ensure_category(db, current_user, data["category_id"])

    tasks = db.scalars(
        select(Task).where(Task.user_id == current_user.id, Task.id.in_(payload.ids))
    ).all()
    if not tasks:
        raise NotFoundError("没有找到可修改的任务")

    for task in tasks:
        for field, value in data.items():
            setattr(task, field, value)
    db.commit()
    return success({"updated": len(tasks)}, f"已更新 {len(tasks)} 条任务")
