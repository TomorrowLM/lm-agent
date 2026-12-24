"""匿名用户的数据访问。"""

from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import User


async def get_or_create_user(db: AsyncSession, token_hash: str) -> User:
    """按凭证哈希获取或创建用户，并更新已有用户的活动时间。"""
    result = await db.execute(select(User).where(User.anonymous_token_hash == token_hash))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(anonymous_token_hash=token_hash)
        db.add(user)
    else:
        user.last_seen_at = datetime.now(timezone.utc)
    await db.flush()
    return user


async def delete_inactive_users(db: AsyncSession, cutoff: datetime) -> int:
    """删除截止时间前未活动的用户，事务由调用方管理。"""
    result = await db.execute(delete(User).where(User.last_seen_at < cutoff))
    return int(result.rowcount or 0)
