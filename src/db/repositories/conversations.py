"""聊天会话的数据访问。"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Conversation


async def list_for_user(db: AsyncSession, user_id: str) -> list[Conversation]:
    """按更新时间倒序列出指定用户的会话。"""
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
    )
    return list(result.scalars().all())


async def get_for_user(
    db: AsyncSession, conversation_id: str, user_id: str
) -> Conversation | None:
    """仅当会话属于指定用户时返回会话。"""
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def create_for_user(db: AsyncSession, user_id: str) -> Conversation:
    """为指定用户创建会话；事务由调用方提交。"""
    conversation = Conversation(user_id=user_id)
    db.add(conversation)
    await db.flush()
    return conversation
