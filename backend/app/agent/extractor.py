"""非结构化文本 -> 结构化任务的抽取器。

思路：给大模型一段会议纪要 / 聊天记录 / 通知，让它按固定 JSON 结构输出多条任务，
后端做严格校验（时间可解析、字段兜底），再交给前端二次确认后入库。
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta

from langchain_core.messages import HumanMessage, SystemMessage
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.assistant import WEEKDAY_CN, _build_llm, ensure_llm_ready
from app.core.exceptions import ApiError
from app.models.category import Category
from app.models.user import User

EXTRACT_PROMPT = """你是任务抽取助手。从用户给出的文本中识别所有需要执行的事项，输出 JSON 数组，不要输出任何解释文字。

今天是 {today}（星期{weekday}），时区 Asia/Shanghai。

输出格式：
[
  {{
    "title": "任务标题（精简，不超过 30 字）",
    "start_time": "YYYY-MM-DD HH:MM:SS",
    "end_time": "YYYY-MM-DD HH:MM:SS",
    "category": "分类名",
    "priority": "高/中/低",
    "location": "地点，如会议室 A301、图书馆 3F、线上；未提及时填 null",
    "description": "来自原文的补充信息"
  }}
]

抽取规则：
1. 一句话里有多个事项要拆成多条，例如「周三交稿，周六去科技馆」是两条。
2. 相对时间必须换算成具体日期：「下周二」按今天推算到下一个周二；「周三」指本周三，若已过去则指下一个周三。
3. 只给时间点没给结束时间，默认持续 1 小时；「下班前/晚上」这类模糊表达取 18:00，时长 1 小时。
4. category 只能从以下分类中选择：{categories}；实在不合适填「其他」。
5. priority 未提及时填「中」；「紧急/重要/尽快」填「高」。
6. 「记得带/提前订票」这类提示并入对应任务的 description，不要单独成为一条。
7. 识别原文中的地点（会议室、教室、场馆、线上等）填入 location，未提及则填 null。
"""

_ALLOWED_PRIORITIES = ("高", "中", "低")


def _extract_json_array(text: str) -> list[dict]:
    """从模型输出里截取 JSON 数组，兼容 ```json 包裹和前后废话。"""
    cleaned = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    start = cleaned.find("[")
    end = cleaned.rfind("]")
    if start == -1 or end == -1 or end <= start:
        raise ApiError("模型没有返回可解析的任务列表，请调整文本后重试", code=502)
    try:
        data = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ApiError(f"任务列表解析失败：{exc.msg}", code=502)
    if not isinstance(data, list):
        raise ApiError("模型返回结构不是数组，请重试", code=502)
    return data


def _parse_dt(value: str | None, fallback: datetime) -> datetime:
    if not value:
        return fallback
    text = str(value).strip().replace("/", "-").replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(text, fmt)
        except ValueError:
            continue
        if fmt == "%Y-%m-%d":
            parsed = parsed.replace(hour=fallback.hour, minute=fallback.minute)
        return parsed
    return fallback


def extract_tasks(db: Session, user: User, text: str) -> list[dict]:
    """调用大模型抽取任务，返回可直接写库的字段（含 category_id）。"""
    ensure_llm_ready()

    categories = db.scalars(
        select(Category).where(Category.user_id == user.id).order_by(Category.sort_order.asc())
    ).all()
    category_names = [item.name for item in categories] or ["工作", "个人", "学习", "其他"]
    name_to_id = {item.name: item.id for item in categories}

    now = datetime.now()
    system = EXTRACT_PROMPT.format(
        today=now.strftime("%Y-%m-%d"),
        weekday=WEEKDAY_CN[now.weekday()],
        categories="、".join(category_names),
    )

    try:
        raw = _build_llm().invoke(
            [SystemMessage(content=system), HumanMessage(content=text)]
        ).content
    except Exception as exc:
        raise ApiError(f"大模型调用失败：{exc.__class__.__name__}，请检查网络或 API Key", code=502)

    items = _extract_json_array(raw if isinstance(raw, str) else str(raw))

    tasks: list[dict] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        base = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        start = _parse_dt(item.get("start_time"), base)
        end = _parse_dt(item.get("end_time"), start + timedelta(hours=1))
        if end <= start:
            end = start + timedelta(hours=1)

        category = str(item.get("category") or "").strip()
        priority = str(item.get("priority") or "中").strip()
        location = str(item.get("location") or "").strip()[:200]
        tasks.append(
            {
                "title": title[:200],
                "start_time": start.strftime("%Y-%m-%d %H:%M:%S"),
                "end_time": end.strftime("%Y-%m-%d %H:%M:%S"),
                "category": category or "其他",
                "category_id": name_to_id.get(category),
                "priority": priority if priority in _ALLOWED_PRIORITIES else "中",
                "location": location or None,
                "description": (str(item.get("description") or "").strip() or None),
            }
        )
    return tasks
