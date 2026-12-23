"""智能体接口：自然语言查询对话 + 文本任务抽取。

接口职责划分：
- /agent/chat          一轮问答，内部完成工具调用与多轮记忆
- /agent/history       取最近对话，前端刷新后可恢复上下文
- /agent/extract       只抽取不入库，交前端确认
- /agent/extract/save  用户确认后批量入库
"""

import json
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.agent.assistant import ensure_llm_ready, run_chat, run_chat_stream
from app.agent.extractor import extract_tasks
from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import ApiError, success
from app.models.category import Category
from app.models.chat import ChatMessage
from app.models.task import Task
from app.models.user import User
from app.schemas.agent import ChatIn, ChatMessageOut, ExtractIn, ExtractSaveIn

router = APIRouter(prefix="/agent", tags=["智能体"])


@router.get("/status", summary="智能体可用状态")
def agent_status(current_user: User = Depends(get_current_user)):
    return success(
        {
            "llm_ready": bool(settings.LLM_API_KEY),
            "model": settings.LLM_MODEL,
            "base_url": settings.LLM_BASE_URL,
        }
    )


@router.post("/chat", summary="自然语言任务查询（支持多轮）")
def chat(
    payload: ChatIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = run_chat(db, current_user, payload.message.strip())
    return success(result)


@router.post("/chat/stream", summary="自然语言任务查询（SSE 流式输出）", response_model=None)
def chat_stream(
    payload: ChatIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    message = payload.message.strip()
    ensure_llm_ready()

    def events():
        for event, data in run_chat_stream(db, current_user, message):
            yield f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/history", summary="获取对话历史", response_model=None)
def history(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.id.desc())
        .limit(limit)
    ).all()
    items = []
    for row in reversed(rows):
        try:
            tasks = json.loads(row.tasks_json) if row.tasks_json else []
            tool_calls = json.loads(row.tool_calls_json) if row.tool_calls_json else []
        except (TypeError, ValueError):
            tasks, tool_calls = [], []
        items.append(
            ChatMessageOut(
                id=row.id,
                role=row.role,
                content=row.content,
                tasks=tasks if isinstance(tasks, list) else [],
                tool_calls=tool_calls if isinstance(tool_calls, list) else [],
                created_at=row.created_at,
            ).model_dump(mode="json")
        )
    return success({"items": items})


@router.delete("/history", summary="清空对话历史")
def clear_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db.execute(delete(ChatMessage).where(ChatMessage.user_id == current_user.id))
    db.commit()
    return success({"cleared": True}, "对话历史已清空")


@router.post("/extract", summary="从非结构化文本抽取任务（不入库）")
def extract(
    payload: ExtractIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tasks = extract_tasks(db, current_user, payload.text)
    return success({"tasks": tasks, "raw_count": len(tasks)})


@router.post("/extract/save", summary="确认后批量写入抽取结果")
def save_extracted(
    payload: ExtractSaveIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not payload.tasks:
        raise ApiError("没有待添加的任务")

    own_category_ids = set(
        db.scalars(select(Category.id).where(Category.user_id == current_user.id)).all()
    )

    created = []
    for item in payload.tasks:
        title = item.title.strip()[:200]
        if not title:
            raise ApiError("任务标题不能为空")
        try:
            start = datetime.fromisoformat(item.start_time.replace(" ", "T"))
            end = datetime.fromisoformat(item.end_time.replace(" ", "T"))
        except ValueError:
            raise ApiError(f"任务「{title}」的时间格式不正确")

        if end < start:
            raise ApiError(f"任务「{title}」的结束时间早于开始时间")
        if end == start:
            end = start.replace(microsecond=0) + timedelta(hours=1)

        category_id = item.category_id if item.category_id in own_category_ids else None
        task = Task(
            user_id=current_user.id,
            category_id=category_id,
            title=title,
            description=item.description,
            location=(item.location or "").strip()[:200] or None,
            start_time=start,
            end_time=end,
            priority=item.priority if item.priority in ("高", "中", "低") else "中",
            status="待办",
        )
        db.add(task)
        created.append(task)

    if not created:
        raise ApiError("没有可写入的有效任务，请检查时间格式")
    db.commit()
    for task in created:
        db.refresh(task)

    return success(
        {"created": len(created), "ids": [task.id for task in created]},
        f"已添加 {len(created)} 条任务",
    )
