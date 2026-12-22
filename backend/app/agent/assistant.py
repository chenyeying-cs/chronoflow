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

from langchain.agents import AgentExecutor, create_tool_calling_agent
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

SYSTEM_PROMPT = """你是「智能日程助手」，服务于一个日程管理系统的登录用户。
今天是 {today}（星期{weekday}），时区 Asia/Shanghai。

工作规则：
1. 只使用工具返回的数据回答，绝不编造任务、数量或时间。
2. 遇到「今天 / 本周 / 上周 / 下周 / 本月 / 下个月5号」等相对时间，先按今天日期换算成具体日期，再调用工具。
3. 查询类问题调用 query_tasks 或 count_tasks；不确定分类名称时先调用 list_categories。
4. 用户让你加任务时调用 create_task，信息不全就先问清楚缺的字段。
5. 回答用中文，先给一句话结论，再用「- 」逐条列出关键任务（时间 + 标题 + 分类 + 优先级），不要重复输出 JSON。
6. 如果查不到数据，直接说明「这段时间没有符合条件的任务」，不要臆测。
7. 只要问题涉及任务的数量、清单或时间，必须先调用工具拿最新数据；历史对话只用来理解「这些 / 它们」之类指代，不能把上一轮的回答当成数据源。
8. 查「未完成」的任务时，把 status 传成「未完成」，不要自己再按状态过滤一遍。
"""


def ensure_llm_ready() -> None:
    """未配置密钥时给出可操作的提示，而不是让请求以 500 收场。"""
    if not settings.LLM_API_KEY:
        raise ApiError(
            "尚未配置大模型密钥：请在 backend/.env 中填写 LLM_API_KEY（DeepSeek 开放平台申请）后重启后端",
            code=503,
        )


def _build_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.LLM_MODEL,
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL,
        temperature=0.2,
        timeout=90,
        max_retries=1,
    )


def load_history(db: Session, user: User, limit: int = HISTORY_LIMIT) -> list:
    """取最近若干条对话，转成 LangChain 消息对象供 prompt 使用。"""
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
            messages.append(AIMessage(content=row.content))
    return messages


def save_message(db: Session, user: User, role: str, content: str) -> None:
    db.add(ChatMessage(user_id=user.id, role=role, content=content))
    db.commit()


def _collect_tool_output(intermediate_steps: list) -> tuple[list[str], list[dict]]:
    """从中间步骤里挑出工具名，并把查询到的任务汇总给前端渲染。"""
    used: list[str] = []
    tasks: list[dict] = []
    seen: set[int] = set()
    for action, observation in intermediate_steps:
        name = getattr(action, "tool", "")
        if name and name not in used:
            used.append(name)
        try:
            payload = json.loads(observation)
        except (TypeError, ValueError):
            continue
        items = payload.get("tasks") if isinstance(payload, dict) else None
        if not isinstance(items, list):
            continue
        for item in items:
            task_id = item.get("id")
            if task_id in seen:
                continue
            seen.add(task_id)
            tasks.append(item)
    tasks.sort(key=lambda item: item.get("start_time", ""))
    return used, tasks[:30]


def run_chat(db: Session, user: User, message: str) -> dict:
    """执行一轮对话，返回回答文本、命中的任务与调用过的工具。"""
    ensure_llm_ready()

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
    agent = create_tool_calling_agent(_build_llm(), tools, prompt)
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=False,
        max_iterations=6,
        handle_parsing_errors=True,
        return_intermediate_steps=True,
    )

    try:
        result = executor.invoke({"input": message, "history": load_history(db, user)})
    except Exception as exc:  # 网络、鉴权、限流等统一兜底
        raise ApiError(f"大模型调用失败：{exc.__class__.__name__}，请检查网络或 API Key", code=502)

    answer = (result.get("output") or "").strip() or "抱歉，我暂时没能整理出答案，请换个说法再试一次。"
    used, tasks = _collect_tool_output(result.get("intermediate_steps") or [])

    save_message(db, user, "user", message)
    save_message(db, user, "assistant", answer)

    return {"answer": answer, "tasks": tasks, "tool_calls": used}
