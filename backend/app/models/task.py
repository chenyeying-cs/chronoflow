"""任务表模型。

priority: 高 / 中 / 低
status:   待办 / 进行中 / 已完成
数据库层用 ENUM 约束，ORM 侧用 VARCHAR 承接，避免枚举同步问题。
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

PRIORITIES = ("高", "中", "低")
STATUSES = ("待办", "进行中", "已完成")


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        Index("idx_task_user_start", "user_id", "start_time"),
        Index("idx_task_user_status", "user_id", "status"),
        Index("idx_task_user_priority", "user_id", "priority"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    category_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, comment="任务标题")
    description: Mapped[str | None] = mapped_column(Text, nullable=True, comment="详细描述")
    location: Mapped[str | None] = mapped_column(String(200), nullable=True, comment="地点")
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False, comment="开始时间")
    end_time: Mapped[datetime] = mapped_column(DateTime, nullable=False, comment="结束时间")
    priority: Mapped[str] = mapped_column(String(10), nullable=False, default="中")
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="待办")
    remark: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # 单向外键关系，便于序列化时带出分类名称与颜色
    category = relationship("Category", lazy="selectin")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Task id={self.id} title={self.title!r}>"
