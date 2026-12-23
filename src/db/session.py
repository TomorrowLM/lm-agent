"""基于配置的数据库 URL 创建 SQLAlchemy 异步会话。"""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from core.config import settings

# 创建可复用的异步 Engine；它管理数据库连接池，不是单条连接。
# echo=settings.debug 在调试模式下输出 SQL 日志。
engine = create_async_engine(settings.database_url, echo=settings.debug)

# 会话工厂：每次调用都创建绑定到 engine 的 AsyncSession。
# 提交后不自动过期 ORM 对象属性，便于读取；需要新数据时仍应重新查询。
async_session_factory = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


# 异步生成器，供调用方获取一个有明确生命周期的数据库会话。
async def get_db() -> AsyncIterator[AsyncSession]:
    # 调用方完成后生成器退出 async with，session 会关闭并归还连接。
    async with async_session_factory() as session:
        # 将会话交给调用方；调用方完成后，执行流返回并退出上面的上下文。
        yield session
