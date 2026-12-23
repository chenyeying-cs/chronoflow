"""任务的请求与响应模型。"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.category import CategoryBrief

Priority = Literal["高", "中", "低"]
Status = Literal["待办", "进行中", "已完成"]


class TaskBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    location: str | None = Field(default=None, max_length=200)
    start_time: datetime
    end_time: datetime
    category_id: int | None = None
    priority: Priority = "中"
    status: Status = "待办"
    remark: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _check_time_range(self) -> "TaskBase":
        if self.end_time < self.start_time:
            raise ValueError("结束时间不能早于开始时间")
        return self


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    location: str | None = Field(default=None, max_length=200)
    start_time: datetime | None = None
    end_time: datetime | None = None
    category_id: int | None = None
    priority: Priority | None = None
    status: Status | None = None
    remark: str | None = Field(default=None, max_length=500)


class TaskStatusUpdate(BaseModel):
    status: Status


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None = None
    location: str | None = None
    start_time: datetime
    end_time: datetime
    category_id: int | None = None
    priority: Priority
    status: Status
    remark: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    category: CategoryBrief | None = None


class BatchDeleteIn(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=200)


class BatchUpdateIn(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=200)
    category_id: int | None = None
    priority: Priority | None = None
    status: Status | None = None
    shift_minutes: int | None = Field(default=None, ge=-43200, le=43200, description="批量顺延时间（分钟，可为负）")


class BatchRestoreIn(BaseModel):
    items: list[TaskCreate] = Field(min_length=1, max_length=200)
