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
    token = anon_id or generate_anonymous_token()
    user = await get_or_create_user(db, hash_token(token))
    await db.commit()  # 持久化创建或续期的用户记录
    response.set_cookie(
        key=ANONYMOUS_COOKIE_NAME,
        value=token,
        max_age=ANONYMOUS_COOKIE_MAX_AGE_SECONDS,
        httponly=True,
        samesite="lax",
        secure=False,
    )
    return user