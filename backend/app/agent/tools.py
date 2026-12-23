"""智能体可调用的数据工具（LangChain Tool）。

设计要点：
1. 每个工具只做一件事，参数尽量扁平，便于大模型填参；
2. 全部绑定当前登录用户，天然做到数据隔离，模型无法越权查询他人数据；
3. 返回值统一为 JSON 字符串，模型可直接读取，前端也可复用同一份结构。
"""

from __future__ import annotations

import json
from datetime import datetime, time, timedelta

from langchain_core.tools import StructuredTool
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.task import Task
from app.models.user import User

# 单次查询返回上限，避免一次拉太多数据把上下文撑爆
_MAX_ITEMS = 60


def _parse_dt(value: str | None, *, end_of_day: bool = False) -> datetime | None:
    """把 'YYYY-MM-DD' 或 'YYYY-MM-DD HH:MM(:SS)' 解析成 datetime。

    只给日期时，起点取 00:00:00，终点取 23:59:59，保证「某天」的边界符合直觉。
    """
    if not value:
        return None
    text = str(value).strip().replace("/", "-")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(text, fmt)
        except ValueError:
            continue
        if fmt == "%Y-%m-%d":
            return datetime.combine(parsed.date(), time(23, 59, 59)) if end_of_day else parsed
        return parsed
    return None


def _task_brief(task: Task) -> dict:
    return {
        "id": task.id,
        "title": task.title,
        "start_time": task.start_time.strftime("%Y-%m-%d %H:%M"),
        "end_time": task.end_time.strftime("%Y-%m-%d %H:%M"),
        "category": task.category.name if task.category else "未分类",
        "category_color": task.category.color if task.category else "#909399",
        "priority": task.priority,
        "status": task.status,
        "location": task.location or "",
        "description": task.description or "",
    }


def build_tools(db: Session, user: User) -> list[StructuredTool]:
    """按当前用户构造工具集合，工具内部自带归属校验。"""

    def query_tasks(
        start: str = "",
        end: str = "",
        category: str = "",
        status: str = "",
        priority: str = "",
        location: str = "",
        keyword: str = "",
    ) -> str:
        """查询当前用户的任务，返回任务列表与统计。

        start/end：时间区间，格式 YYYY-MM-DD 或 YYYY-MM-DD HH:MM，留空表示不限；
        category：分类名称，如 工作、学习；status：待办/进行中/已完成；
        priority：高/中/低；location：地点关键词；keyword：标题、地点或描述的关键词。
        """
        conditions = [Task.user_id == user.id]
        start_dt = _parse_dt(start)
        end_dt = _parse_dt(end, end_of_day=True)
        if start_dt:
            conditions.append(Task.end_time >= start_dt)
        if end_dt:
            conditions.append(Task.start_time <= end_dt)
        if category:
            conditions.append(Task.category.has(Category.name == category.strip()))
        if status:
            wanted = [part.strip() for part in status.replace("，", ",").split(",") if part.strip()]
            # 支持「未完成」这类反向条件，避免模型为了排除已完成而多查一次
            if any(part in ("未完成", "未结束") for part in wanted):
                conditions.append(Task.status != "已完成")
            else:
                conditions.append(Task.status.in_(wanted))
        if priority:
            conditions.append(Task.priority == priority.strip())
        if location:
            conditions.append(Task.location.like(f"%{location.strip()}%"))
        if keyword:
            like = f"%{keyword.strip()}%"
            conditions.append(
                Task.title.like(like) | Task.description.like(like) | Task.location.like(like)
            )

        rows = db.scalars(
            select(Task).where(*conditions).order_by(Task.start_time.asc()).limit(_MAX_ITEMS)
        ).all()
        items = [_task_brief(task) for task in rows]

        stats = {
            "total": len(items),
            "by_status": {},
            "by_priority": {},
            "by_category": {},
        }
        for item in items:
            stats["by_status"][item["status"]] = stats["by_status"].get(item["status"], 0) + 1
            stats["by_priority"][item["priority"]] = stats["by_priority"].get(item["priority"], 0) + 1
            stats["by_category"][item["category"]] = stats["by_category"].get(item["category"], 0) + 1

        return json.dumps(
            {"range": {"start": start or "不限", "end": end or "不限"}, "stats": stats, "tasks": items},
            ensure_ascii=False,
        )

    def list_categories() -> str:
        """列出当前用户的全部任务分类名称与颜色，用于确定分类归属。"""
        rows = db.scalars(
            select(Category).where(Category.user_id == user.id).order_by(Category.sort_order.asc())
        ).all()
        return json.dumps(
            [{"name": item.name, "color": item.color, "id": item.id} for item in rows],
            ensure_ascii=False,
        )

    def create_task(
        title: str,
        start_time: str,
        end_time: str = "",
        category: str = "",
        priority: str = "中",
        location: str = "",
        description: str = "",
    ) -> str:
        """新建一条任务。

        title 必填；start_time 格式 YYYY-MM-DD HH:MM；
        end_time 留空则默认 1 小时；category 传分类名称；priority 高/中/低；location 传地点。
        """
        start_dt = _parse_dt(start_time)
        if not start_dt:
            return json.dumps({"ok": False, "error": "开始时间格式不正确，应为 YYYY-MM-DD HH:MM"}, ensure_ascii=False)
        end_dt = _parse_dt(end_time) or start_dt + timedelta(hours=1)
        if end_dt < start_dt:
            return json.dumps({"ok": False, "error": "结束时间不能早于开始时间"}, ensure_ascii=False)

        category_id = None
        if category:
            found = db.scalar(
                select(Category).where(Category.user_id == user.id, Category.name == category.strip())
            )
            category_id = found.id if found else None

        task = Task(
            user_id=user.id,
            category_id=category_id,
            title=title.strip()[:200],
            description=description or None,
            location=location.strip()[:200] or None,
            start_time=start_dt,
            end_time=end_dt,
            priority=priority if priority in ("高", "中", "低") else "中",
            status="待办",
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        return json.dumps({"ok": True, "task": _task_brief(task)}, ensure_ascii=False)

    def count_tasks(
        start: str = "", end: str = "", category: str = "", status: str = "", priority: str = "", location: str = ""
    ) -> str:
        """按条件统计任务数量，回答「这周有多少个任务」「完成了几个」这类问题时使用。"""
        payload = json.loads(
            query_tasks(
                start=start, end=end, category=category, status=status, priority=priority, location=location
            )
        )
        return json.dumps(payload["stats"], ensure_ascii=False)

    return [
        StructuredTool.from_function(
            func=query_tasks,
            name="query_tasks",
            description=(
                "查询任务列表。支持时间区间 start/end（YYYY-MM-DD）、分类名称 category、"
                "状态 status（待办/进行中/已完成，多个用逗号分隔，传「未完成」表示排除已完成）、"
                "优先级 priority（高/中/低）、地点 location 和关键词 keyword（含地点），"
                "返回任务明细与按状态、优先级、分类的统计。"
            ),
        ),
        StructuredTool.from_function(
            func=count_tasks,
            name="count_tasks",
            description="只统计任务数量，参数同 query_tasks（含 location），返回按状态/优先级/分类的计数。",
        ),
        StructuredTool.from_function(
            func=list_categories,
            name="list_categories",
            description="列出全部任务分类名称与颜色，新建任务前若不确定分类名称可先调用。",
        ),
        StructuredTool.from_function(
            func=create_task,
            name="create_task",
            description="新建一条任务。需要 title、start_time（YYYY-MM-DD HH:MM），可附 end_time、category、priority、location、description。",
        ),
    ]
