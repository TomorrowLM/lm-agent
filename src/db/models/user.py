"""匿名用户 ORM 模型。"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base
from db.types import UUID_TYPE


def _new_uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """匿名用户 ORM 模型；每条记录对应一个用户。"""

    __tablename__ = "users"

    # UUID 主键；插入时若未指定 id，SQLAlchemy 会调用 _new_uuid 生成字符串。
    id: Mapped[str] = mapped_column(UUID_TYPE, primary_key=True, default=_new_uuid)

    # 保存匿名凭证的哈希值；不在此模型中计算哈希。
    # unique 保证值不重复，index 建索引以便按哈希查找用户。
    anonymous_token_hash: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )

    # 插入时未提供值则由 SQLAlchemy 调用 _utcnow，保存带 UTC 时区的时间。
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    # 初始最近活动时间；后续活动时需由应用代码更新，不会因 default 自动刷新。
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    # 一个 User 可关联多个 Conversation；与 Conversation.user 配对，这是 ORM 属性而非数据库列。
    # User 删除时 ORM 级联处理会话；从集合移除会话也会触发 delete-orphan。
    # 数据库级 ON DELETE CASCADE 则配置在 Conversation.user_id 外键上。
    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
