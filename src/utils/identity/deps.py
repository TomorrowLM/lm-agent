"""FastAPI 匿名用户依赖：处理 Cookie 并获取用户。"""

from fastapi import Cookie, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import User
from db.repositories.users import get_or_create_user
from db.session import get_db
from utils.identity.token import generate_anonymous_token, hash_token

ANONYMOUS_COOKIE_NAME = "anon_id"
ANONYMOUS_COOKIE_MAX_AGE_SECONDS = 365 * 24 * 3600


async def get_anonymous_user(
    response: Response,
    db: AsyncSession = Depends(get_db),
    anon_id: str | None = Cookie(default=None, alias=ANONYMOUS_COOKIE_NAME),
) -> User:
    """使用 Cookie 中的凭证获取用户，首次访问时创建凭证。"""
    token = anon_id or generate_anonymous_token()
    user = await get_or_create_user(db, hash_token(token))
    await db.commit()
    response.set_cookie(
        key=ANONYMOUS_COOKIE_NAME,
        value=token,
        max_age=ANONYMOUS_COOKIE_MAX_AGE_SECONDS,
        httponly=True,
        samesite="lax",
        secure=False,  # 本地 HTTP 开发；HTTPS 部署时应启用 Secure。
    )
    return user
