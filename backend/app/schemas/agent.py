"""智能体模块的请求 / 响应模型。"""

from datetime import datetime

from pydantic import BaseModel, Field


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000, description="用户自然语言输入")
    conversation_id: str | None = Field(default=None, description="会话标识，预留字段")


class ChatOut(BaseModel):
    answer: str
    tasks: list[dict] = Field(default_factory=list, description="本次查询命中的任务，供前端渲染并可跳转日历")
    tool_calls: list[str] = Field(default_factory=list, description="本轮实际调用的工具名，便于演示工具调用能力")


class ChatMessageOut(BaseModel):
    id: int
    role: str
    content: str
    tasks: list[dict] = Field(default_factory=list)
    tool_calls: list[str] = Field(default_factory=list)
    created_at: datetime | None = None


class ExtractIn(BaseModel):
    text: str = Field(min_length=1, max_length=5000, description="会议纪要、聊天记录、通知等非结构化文本")


class ExtractedTask(BaseModel):
    title: str
    start_time: str = Field(description="格式 YYYY-MM-DD HH:MM:SS")
    end_time: str = Field(description="格式 YYYY-MM-DD HH:MM:SS")
    category: str | None = Field(default=None, description="分类名称，可能为空")
    category_id: int | None = None
    priority: str = Field(default="中")
    location: str | None = Field(default=None, description="地点，可能为空")
    description: str | None = None


class ExtractOut(BaseModel):
    tasks: list[ExtractedTask]
    raw_count: int = 0


class ExtractSaveIn(BaseModel):
    tasks: list[ExtractedTask] = Field(min_length=1)
