"""周期性清理长期未活动的匿名用户。"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from db.repositories.users import delete_inactive_users
from db.session import async_session_factory

logger = logging.getLogger(__name__)
CLEANUP_INTERVAL_SECONDS = 24 * 60 * 60
INACTIVE_DAYS = 365


async def cleanup_once() -> int:
    """删除超过保留期限未活动的用户，并返回删除数量。"""
    cutoff = datetime.now(timezone.utc) - timedelta(days=INACTIVE_DAYS)
    async with async_session_factory() as session:
        count = await delete_inactive_users(session, cutoff)
        await session.commit()
        return count


async def anonymous_user_cleanup_loop() -> None:
    """每天运行一次清理；单次失败会记录日志并在下一周期重试。"""
    logger.info(
        "匿名用户清理循环已启动（间隔 %d 秒）", CLEANUP_INTERVAL_SECONDS
    )
    while True:
        try:
            await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)
            count = await cleanup_once()
            if count:
                logger.info("清理了 %d 个过期匿名用户", count)
        except asyncio.CancelledError:
            logger.info("匿名用户清理循环已取消")
            raise
        except Exception:
            logger.exception("匿名用户清理失败，将在下一个周期重试")
