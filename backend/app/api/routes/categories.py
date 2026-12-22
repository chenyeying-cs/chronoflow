"""任务分类管理。分类按用户隔离，删除分类不会删除任务，只把任务的分类置空。"""

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.exceptions import ApiError, NotFoundError, success
from app.models.category import Category
from app.models.task import Task
from app.models.user import User
from app.schemas.category import CategoryCreate, CategoryOut, CategoryUpdate

router = APIRouter(prefix="/categories", tags=["任务分类"])


def _get_own_category(db: Session, user: User, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if category is None or category.user_id != user.id:
        raise NotFoundError("分类不存在")
    return category


@router.get("", summary="获取当前用户的全部分类")
def list_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    count_sub = (
        select(Task.category_id.label("cid"), func.count(Task.id).label("cnt"))
        .where(Task.user_id == current_user.id)
        .group_by(Task.category_id)
        .subquery()
    )
    stmt = (
        select(Category, func.coalesce(count_sub.c.cnt, 0))
        .outerjoin(count_sub, count_sub.c.cid == Category.id)
        .where(Category.user_id == current_user.id)
        .order_by(Category.sort_order, Category.id)
    )
    items = []
    for category, task_count in db.execute(stmt).all():
        dto = CategoryOut.model_validate(category)
        dto.task_count = int(task_count)
        items.append(dto.model_dump(mode="json"))
    return success(items)


@router.post("", summary="新增分类", status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    category = Category(user_id=current_user.id, **payload.model_dump())
    try:
        db.add(category)
        db.commit()
        db.refresh(category)
    except IntegrityError:
        db.rollback()
        raise ApiError("已存在同名分类，请换一个名称")
    except SQLAlchemyError as exc:
        db.rollback()
        raise ApiError(f"新增分类失败：{exc.__class__.__name__}", code=500)

    return success(CategoryOut.model_validate(category).model_dump(mode="json"), "分类已创建")


@router.put("/{category_id}", summary="修改分类")
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    category = _get_own_category(db, current_user, category_id)
    data = payload.model_dump(exclude_unset=True, exclude_none=True)
    if not data:
        raise ApiError("没有需要修改的内容")
    if "name" in data:
        data["name"] = data["name"].strip()
        if not data["name"]:
            raise ApiError("分类名称不能为空")

    for field, value in data.items():
        setattr(category, field, value)

    try:
        db.commit()
        db.refresh(category)
    except IntegrityError:
        db.rollback()
        raise ApiError("已存在同名分类，请换一个名称")

    return success(CategoryOut.model_validate(category).model_dump(mode="json"), "分类已更新")


@router.delete("/{category_id}", summary="删除分类")
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    category = _get_own_category(db, current_user, category_id)
    try:
        db.delete(category)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise ApiError(f"删除失败：{exc.__class__.__name__}", code=500)
    return success({"id": category_id}, "分类已删除，相关任务保留但不再属于该分类")
