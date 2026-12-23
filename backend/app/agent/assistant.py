"""自然语言任务查询智能体。

架构：LangChain Tool-Calling Agent
    用户问题 -> ChatPrompt(系统提示 + 历史对话 + 本轮问题) -> 大模型决策
        -> 命中工具则调用 query_tasks / count_tasks / list_categories / create_task
        -> 工具结果回填 -> 模型汇总成自然语言
    最终返回「自然语言总结 + 结构化任务列表 + 本轮用到的工具名」。

多轮记忆：历史消息存 chat_messages 表，调用时按时间取最近 N 条塞回 prompt。
"""

from __future__ import annotations

import json
from datetime import datetime
from queue import Queue
from threading import Thread

from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.tools import build_tools
from app.core.config import settings
from app.core.exceptions import ApiError
from app.models.chat import ChatMessage
from app.models.user import User

WEEKDAY_CN = "一二三四五六日"
HISTORY_LIMIT = 12
HISTORY_ANSWER_PLACEHOLDER = "（上一轮已基于工具查询作答，本轮请重新调用工具获取最新数据）"

SYSTEM_PROMPT = """你是「智能日程助手」，服务于一个日程管理系统的登录用户。
今天是 {today}（星期{weekday}），时区 Asia/Shanghai。

工作规则：
1. 只使用工具返回的数据回答，绝不编造任务、数量或时间。
2. 遇到「今天 / 本周 / 上周 / 下周 / 本月 / 下个月5号」等相对时间，先按今天日期换算成具体日期，再调用工具。
3. 查询类问题调用 query_tasks 或 count_tasks；不确定分类名称时先调用 list_categories。
4. 用户让你加任务时调用 create_task，信息不全就先问清楚缺的字段。
5. 回答用中文，先给一句话结论，再用「- 」逐条列出关键任务（时间 + 标题 + 分类 + 优先级），不要重复输出 JSON。
6. 如果查不到数据，直接说明「这段时间没有符合条件的任务」，不要臆测。
7. 只要问题涉及任务的数量、清单或时间，必须先调用工具拿最新数据；历史对话只用来理解「这些 / 它们」之类指代，不能把上一轮的回答当成数据源。即使历史里出现过完全相同或相似的问题和答案，本轮仍必须重新调用工具，禁止直接复述历史答案。
8. 查「未完成」的任务时，把 status 传成「未完成」，不要自己再按状态过滤一遍。
9. 涉及地点时用 location 或 keyword 参数查询；创建任务时把地点填进 create_task 的 location 参数。
"""


def ensure_llm_ready() -> None:
    """未配置密钥时给出可操作的提示，而不是让请求以 500 收场。"""
    if not settings.LLM_API_KEY:
        raise ApiError(
            "尚未配置大模型密钥：请在 backend/.env 中填写 LLM_API_KEY（DeepSeek 开放平台申请）后重启后端",
            code=503,
        )


def _build_llm(streaming: bool = False) -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.LLM_MODEL,
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL,
        temperature=0.2,
        timeout=90,
        max_retries=1,
        streaming=streaming,
    )


def load_history(db: Session, user: User, limit: int = HISTORY_LIMIT) -> list:
    """取最近若干条对话作为指代上下文。

    保留问答轮次以便模型理解「这些 / 它们」等指代，但助手的历史回答只回灌占位说明：
    模型容易把历史答复里的任务清单当成实时数据直接复述、绕过工具调用。完整对话仍存库
    供 /history 展示，具体任务始终由本轮调用工具获取。
    """
    rows = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.user_id == user.id)
        .order_by(ChatMessage.id.desc())
        .limit(limit)
    ).all()
    messages = []
    for row in reversed(rows):
        if row.role == "user":
            messages.append(HumanMessage(content=row.content))
        else:
            messages.append(AIMessage(content=HISTORY_ANSWER_PLACEHOLDER))
    return messages


def save_message(
    db: Session,
    user: User,
    role: str,
    content: str,
    tasks: list[dict] | None = None,
    tool_calls: list[str] | None = None,
) -> None:
    db.add(
        ChatMessage(
            user_id=user.id,
            role=role,
            content=content,
            tasks_json=json.dumps(tasks, ensure_ascii=False) if tasks else None,
            tool_calls_json=json.dumps(tool_calls, ensure_ascii=False) if tool_calls else None,
        )
    )
    db.commit()


def _collect_tool_output(intermediate_steps: list) -> tuple[list[str], list[dict], list[dict]]:
    """从中间步骤里挑出工具名、查询到的任务以及本轮新建的任务。"""
    used: list[str] = []
    tasks: list[dict] = []
    created: list[dict] = []
    seen: set[int] = set()
    for action, observation in intermediate_steps:
        name = getattr(action, "tool", "")
        if name and name not in used:
            used.append(name)
        try:
            payload = json.loads(observation)
        except (TypeError, ValueError):
            continue
        if not isinstance(payload, dict):
            continue
        if name == "create_task" and payload.get("ok") and isinstance(payload.get("task"), dict):
            created.append(payload["task"])
        items = payload.get("tasks")
        if not isinstance(items, list):
            continue
        for item in items:
            task_id = item.get("id")
            if task_id in seen:
                continue
            seen.add(task_id)
            tasks.append(item)
    tasks.sort(key=lambda item: item.get("start_time", ""))
    return used, tasks[:30], created


def _build_executor(db: Session, user: User, streaming: bool = False) -> AgentExecutor:
    now = datetime.now()
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                SYSTEM_PROMPT.format(
                    today=now.strftime("%Y-%m-%d"), weekday=WEEKDAY_CN[now.weekday()]
                ),
            ),
            MessagesPlaceholder("history"),
            ("human", "{input}"),
            MessagesPlaceholder("agent_scratchpad"),
        ]
    )
    tools = build_tools(db, user)
    agent = create_tool_calling_agent(_build_llm(streaming=streaming), tools, prompt)
    return AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=False,
        max_iterations=6,
        handle_parsing_errors=True,
        return_intermediate_steps=True,
    )


def run_chat(db: Session, user: User, message: str) -> dict:
    """执行一轮对话，返回回答文本、命中的任务与调用过的工具。"""
    ensure_llm_ready()
    executor = _build_executor(db, user)
    try:
        result = executor.invoke({"input": message, "history": load_history(db, user)})
    except Exception as exc:  # 网络、鉴权、限流等统一兜底
        raise ApiError(f"大模型调用失败：{exc.__class__.__name__}，请检查网络或 API Key", code=502)

    answer = (result.get("output") or "").strip() or "抱歉，我暂时没能整理出答案，请换个说法再试一次。"
    used, tasks, created = _collect_tool_output(result.get("intermediate_steps") or [])

    save_message(db, user, "user", message)
    saved_tasks = tasks + [{**item, "created": True} for item in created]
    save_message(db, user, "assistant", answer, tasks=saved_tasks, tool_calls=used)

    return {"answer": answer, "tasks": tasks, "created_tasks": created, "tool_calls": used}


class _StreamCallback(BaseCallbackHandler):
    """把工具进度与最终回答的 token 实时推给 SSE 队列。"""

    def __init__(self, queue: Queue):
        self.queue = queue

    def on_tool_start(self, serialized: dict, input_str: str, **kwargs) -> None:
        name = (serialized or {}).get("name") or "工具"
        self.queue.put(("stage", {"text": f"正在调用 {name}…"}))

    def on_llm_new_token(self, token: str, **kwargs) -> None:
        chunk = kwargs.get("chunk")
        if chunk is not None and (
            getattr(chunk, "tool_call_chunks", None) or getattr(chunk, "tool_calls", None)
        ):
            return
        if token:
            self.queue.put(("delta", {"text": token}))


def run_chat_stream(db: Session, user: User, message: str):
    """SSE 流式问答：依次产出 stage / delta / done（或 error）事件。"""
    ensure_llm_ready()
    queue: Queue = Queue()
    executor = _build_executor(db, user, streaming=True)
    callback = _StreamCallback(queue)
    history = load_history(db, user)

    def worker() -> None:
        try:
            result = executor.invoke(
                {"input": message, "history": history},
                config={"callbacks": [callback]},
            )
            answer = (result.get("output") or "").strip() or "抱歉，我暂时没能整理出答案，请换个说法再试一次。"
            used, tasks, created = _collect_tool_output(result.get("intermediate_steps") or [])
            save_message(db, user, "user", message)
            saved_tasks = tasks + [{**item, "created": True} for item in created]
            save_message(db, user, "assistant", answer, tasks=saved_tasks, tool_calls=used)
            queue.put(
                (
                    "done",
                    {"answer": answer, "tasks": tasks, "created_tasks": created, "tool_calls": used},
                )
            )
        except Exception as exc:
            queue.put(
                ("error", {"message": f"大模型调用失败：{exc.__class__.__name__}，请检查网络或 API Key"})
            )
        finally:
            queue.put(None)

    Thread(target=worker, daemon=True).start()
    while True:
        event = queue.get()
        if event is None:
            break
        yield event
