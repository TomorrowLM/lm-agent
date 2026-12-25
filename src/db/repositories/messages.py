"""聊天消息的数据访问。"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Message


async def list_for_conversation(
    db: AsyncSession, conversation_id: str
) -> list[Message]:
    """按 sequence 升序读取会话消息。"""
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.sequence)
    )
    return list(result.scalars().all())


def add_message(
    db: AsyncSession,
    *,
    conversation_id: str,
    role: str,
    content: str,
    sequence: int,
    sources: dict | None = None,
) -> Message:
    """将消息加入当前事务；事务提交由调用方负责。"""
    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        sequence=sequence,
        sources=sources,
    )
    db.add(message)
    return message
