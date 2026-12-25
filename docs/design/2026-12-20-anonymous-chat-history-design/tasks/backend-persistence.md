# 实现 PostgreSQL 匿名身份与 PDF 会话持久化（人工执行）

- 需求：2026-12-20-anonymous-chat-history-design
- 任务：backend-persistence
- 执行方式：**人工**，按步骤逐项完成

---

## 整体概览

下面 6 个步骤按顺序执行。每一步都很具体，你可以在任何一步停下来，下次从断点继续。每完成一步，运行验证命令确认无误后再进入下一步。

## 步骤 1：安装依赖并更新项目配置

**目标**：把 SQLAlchemy（异步）、asyncpg、Alembic 加入项目，让 `src/db/` 包可被发现。

### 1.1 安装 Python 依赖

```powershell
cd D:\LM\lm-agent
uv add "sqlalchemy[asyncio]" asyncpg alembic
```

给带方括号的依赖名加引号，避免 zsh 把方括号当作文件名匹配模式。这会把三个包写入 `pyproject.toml` 并更新 `uv.lock`。

### 1.2 注册新包

打开 `pyproject.toml`，找到 `[tool.setuptools.packages.find]` 下的 `include` 列表，在末尾加上 `"db*"`：

```toml
[tool.setuptools.packages.find]
where = ["src"]
include = ["api*", "agent*", "core*", "knowledge*", "memory*", "providers*", "prompts*", "demos*", "db*"]
```

### 1.3 创建 db 包目录

```powershell
mkdir src\db
```

### 1.4 验证

```powershell
uv run python -c "import sqlalchemy; print(sqlalchemy.__version__)"
uv run python -c "import asyncpg; print(asyncpg.__version__)"
```

---

## 步骤 2：建立共享数据层并集中组织数据库类型

**目标**：把通用 SQLAlchemy 代码与 PostgreSQL 专属类型分开。当前只配置 PostgreSQL；以后增加其他数据库时，模型和查询不直接依赖某个数据库的类型。

目标目录：

```text
src/db/
├── __init__.py
├── base.py
├── session.py
├── types/
│   ├── __init__.py
│   └── postgresql.py
├── models/
│   ├── __init__.py
│   ├── user.py
│   ├── conversation.py
│   └── message.py
└── repositories/
    ├── __init__.py
    ├── users.py
    ├── conversations.py
    └── messages.py
```

保留已有的 `src/db/__init__.py`；为 `types/`、`models/` 和 `repositories/` 创建 `__init__.py`。其中 `models/__init__.py` 按 2.3 节导出模型；`types/__init__.py` 定义模型统一使用的类型名。`repositories/__init__.py` 可以留空；这些文件负责让 Python 和 setuptools 识别包，不放数据库业务逻辑。

### 2.1 定义通用 ORM 基类 `src/db/base/__init__.py`

```python
"""所有 ORM 模型共用的 SQLAlchemy 基类。"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
```

### 2.2 在同一类型包中隔离数据库方言

在 `src/db/types/postgresql.py` 放 PostgreSQL 专属类型：

```python
"""PostgreSQL 方言专属类型。"""

from sqlalchemy.dialects.postgresql import JSONB

POSTGRES_JSONB = JSONB()
```

在 `src/db/types/__init__.py` 提供模型统一使用的类型名，并按数据库方言选择具体实现：

```python
"""模型使用的 SQLAlchemy 类型；按数据库方言选择实际实现。"""

from sqlalchemy import JSON, Uuid

from db.types.postgresql import POSTGRES_JSONB

UUID_TYPE = Uuid(as_uuid=False)
JSON_TYPE = JSON().with_variant(POSTGRES_JSONB, "postgresql")
```

`Uuid` 是 SQLAlchemy 的通用 UUID 类型；`with_variant` 表示按数据库方言替换 JSON 的具体实现。模型仍从 `db.types` 导入 `UUID_TYPE` 和 `JSON_TYPE`，不直接导入 PostgreSQL 方言类型。PostgreSQL 使用 JSONB；其他支持 SQLAlchemy JSON 的关系型数据库使用其对应实现。该写法按 [SQLAlchemy 2.0.59 类型文档](https://docs.sqlalchemy.org/en/20/core/type_basics.html) 核对。

### 2.3 创建分表 ORM 模型

分别创建以下三个文件。字段和约束与当前方案一致。

`src/db/models/user.py`：

```python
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
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(UUID_TYPE, primary_key=True, default=_new_uuid)
    anonymous_token_hash: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
```

`src/db/models/conversation.py`：

```python
"""聊天会话 ORM 模型。"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base
from db.types import UUID_TYPE


def _new_uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(UUID_TYPE, primary_key=True, default=_new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUID_TYPE, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(512), default="新会话")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    user: Mapped["User"] = relationship(back_populates="conversations")
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.sequence",
    )

    __table_args__ = (Index("ix_conversations_user_updated", "user_id", "updated_at"),)
```

`src/db/models/message.py`：

```python
"""聊天消息 ORM 模型。"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base
from db.types import JSON_TYPE, UUID_TYPE


def _new_uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(UUID_TYPE, primary_key=True, default=_new_uuid)
    conversation_id: Mapped[str] = mapped_column(
        UUID_TYPE, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sources: Mapped[dict | None] = mapped_column(JSON_TYPE, nullable=True)
    sequence: Mapped[int] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")

    __table_args__ = (
        UniqueConstraint("conversation_id", "sequence", name="uq_message_sequence"),
    )
```

在 `src/db/models/__init__.py` 导出模型，供路由和 Alembic 统一导入：

```python
from db.models.user import User
from db.models.conversation import Conversation
from db.models.message import Message

__all__ = ["User", "Conversation", "Message"]
```

### 2.4 创建共享 Session 工厂 `src/db/session.py`

```python
"""基于配置的数据库 URL 创建 SQLAlchemy 异步会话。"""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from core.config import settings

engine = create_async_engine(settings.database_url, echo=settings.debug)
async_session_factory = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with async_session_factory() as session:
        yield session
```

连接 URL 选择 SQLAlchemy 驱动；当前填写 PostgreSQL + asyncpg URL。Session 工厂保持通用，不在这里写 PostgreSQL 专属查询。`create_async_engine` 与 `async_sessionmaker` 的用法按 [SQLAlchemy 2.0.59 asyncio 文档](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html) 核对。

### 2.5 验证模型导入

```powershell
uv run python -c "from db.base import Base; from db.models import User, Conversation, Message; print('models OK, tables:', list(Base.metadata.tables.keys()))"
```

应该输出包含 `users`、`conversations`、`messages` 的表名列表。`db.models` 包初始化时必须导入三个模型，否则 Alembic 可能看不到完整 metadata。

---
## 步骤 3：配置数据库连接与 Alembic 迁移

**目标**：在 `Settings` 中增加 `database_url` 字段，初始化 Alembic，生成并检查首版迁移。

### 3.1 在 `src/core/config.py` 的 `Settings` 类中增加

```python
# 数据库
database_url: str = ""
```

### 3.2 初始化 Alembic

```powershell
cd D:\LM\lm-agent
uv run alembic init migrations
```

这会在项目根目录生成 `alembic.ini` 和 `migrations/` 目录。

### 3.3 配置 Alembic 使用异步引擎和你的模型

打开 `alembic.ini`，找到 `sqlalchemy.url` 行，**注释掉或删除它**（改为从环境变量读取）。

打开 `migrations/env.py`，按以下方式修改：

```python
# 在文件顶部的 import 区域添加
import db.models  # noqa: F401 — 导入模型模块，确保所有表注册到 Base.metadata
from core.config import settings
from db.base import Base

# 找到 target_metadata = None，改为
target_metadata = Base.metadata

# 找到 run_migrations_offline 和 run_migrations_online 中对 connectable 的使用。
# 把整段 run_migrations_online 替换为异步版本：

def run_migrations_online() -> None:
    from sqlalchemy.ext.asyncio import create_async_engine

    connectable = create_async_engine(settings.database_url)

    async def do_run_migrations():
        async with connectable.connect() as connection:
            await connection.run_sync(do_run_migrations_sync)

    def do_run_migrations_sync(connection):
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

    import asyncio
    asyncio.run(do_run_migrations())
```

> **如果你觉得改 `env.py` 比较复杂**，这里提供一个更简洁的写法——把 `migrations/env.py` 的 `run_migrations_online` 函数整体替换为：

```python
def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    from sqlalchemy.ext.asyncio import create_async_engine
    import asyncio

    connectable = create_async_engine(settings.database_url)

    def do_migrations(connection):
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

    async def run_async():
        async with connectable.connect() as connection:
            await connection.run_sync(do_migrations)

    asyncio.run(run_async())
```

### 3.4 生成首版迁移

```powershell
uv run alembic revision --autogenerate -m "add users conversations messages"
```

> **注意**：这条命令需要 PostgreSQL 数据库连接。如果没有 PostgreSQL，跳过 3.4 和 3.5，在结果文档中如实标注"迁移因无数据库未生成"。

### 3.5 检查生成的迁移文件

打开 `migrations/versions/` 下新生成的 `.py` 文件，确认 `upgrade()` 包含三张表的创建语句，`downgrade()` 可以删除它们。

### 3.6 验证（如果有数据库）

```powershell
uv run alembic upgrade head
uv run alembic downgrade -1
uv run alembic upgrade head
```

---

## 步骤 4：实现匿名身份与 Cookie 依赖

**目标**：把 Cookie 凭证逻辑留在应用层，把用户表查询放进数据库 repository。

### 4.1 在 `src/utils/identity/token.py` 定义匿名凭证工具

```python
"""匿名访客凭证生成与哈希工具，不访问数据库。"""

import hashlib
import secrets

def generate_anonymous_token() -> str:
    return secrets.token_hex(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
```

### 4.2 在 `src/db/repositories/users.py` 实现用户数据访问

```python
"""匿名用户表的查询与写入。"""

from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import User


async def get_or_create_user(db: AsyncSession, token_hash: str) -> User:
    result = await db.execute(
        select(User).where(User.anonymous_token_hash == token_hash)
    )
    user = result.scalar_one_or_none()
    if user is None:
        user = User(anonymous_token_hash=token_hash)
        db.add(user)
    else:
        user.last_seen_at = datetime.now(timezone.utc)

    await db.flush()
    return user


async def delete_inactive_users(db: AsyncSession, cutoff: datetime) -> int:
    """删除截止时间前未活动的用户；数据库外键级联删除关联数据。"""
    result = await db.execute(delete(User).where(User.last_seen_at < cutoff))
    return int(result.rowcount or 0)
```

### 4.3 在 `src/utils/identity/deps.py` 创建 FastAPI 匿名用户依赖

```python
"""FastAPI 公共依赖 —— 匿名用户识别与数据库会话注入。"""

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
```

Cookie 生成和哈希不依赖 PostgreSQL；只有 `get_or_create_user` 访问 `users` 表。

### 4.4 验证依赖导入

```powershell
uv run python -c "from utils.identity.deps import get_anonymous_user; print('deps OK')"
```

---
## 步骤 5：实现会话 API

**目标**：让 API 路由调用 provider-neutral repositories；路由不直接编写表查询。

### 5.1 更新 `src/api/v1/routes/demo/pdf_search/schemas.py`

在现有内容基础上追加以下模型：

```python
from datetime import datetime


class ConversationItem(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationListResponse(BaseModel):
    conversations: list[ConversationItem]


class CreateConversationResponse(BaseModel):
    id: str
    title: str


class MessageItem(BaseModel):
    role: str
    content: str
    sources: list[str] | None = None
    sequence: int
    created_at: datetime


class MessageListResponse(BaseModel):
    messages: list[MessageItem]
```

### 5.2 创建会话和消息 repositories

在 `src/db/repositories/conversations.py` 中实现会话查询。归属条件包含当前 `user_id`，由 repository 统一执行：

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Conversation


async def list_for_user(db: AsyncSession, user_id: str) -> list[Conversation]:
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
    )
    return list(result.scalars().all())


async def get_for_user(
    db: AsyncSession, conversation_id: str, user_id: str
) -> Conversation | None:
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def create_for_user(db: AsyncSession, user_id: str) -> Conversation:
    conversation = Conversation(user_id=user_id)
    db.add(conversation)
    await db.flush()
    return conversation
```

在 `src/db/repositories/messages.py` 中实现有序读取和新增消息：

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Message


async def list_for_conversation(
    db: AsyncSession, conversation_id: str
) -> list[Message]:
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
    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        sequence=sequence,
        sources=sources,
    )
    db.add(message)
    return message
```

`repositories/__init__.py` 可留空。repository 只负责数据查询和写入；提交事务仍由路由控制。

### 5.3 更新 `src/api/v1/routes/demo/pdf_search/router.py`

完整替换为以下内容。路由只编排请求流程；表查询和写入委托给 repositories：

```python
"""PDF Search HTTP 路由 —— 会话管理、历史读取与持久化问答。"""

import asyncio

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from utils.identity.deps import get_anonymous_user
from api.v1.routes.demo.pdf_search.schemas import (
    ConversationItem,
    ConversationListResponse,
    CreateConversationResponse,
    MessageItem,
    MessageListResponse,
    PdfSearchChatRequest,
    PdfSearchChatResponse,
)
from db.models import User
from db.repositories import conversations, messages
from db.session import get_db
from demos.pdf_search.service import get_pdf_search_service

router = APIRouter()


@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(
    user: User = Depends(get_anonymous_user),
    db: AsyncSession = Depends(get_db),
) -> ConversationListResponse:
    items = await conversations.list_for_user(db, user.id)
    return ConversationListResponse(
        conversations=[
            ConversationItem(
                id=item.id,
                title=item.title,
                created_at=item.created_at,
                updated_at=item.updated_at,
            )
            for item in items
        ]
    )


@router.post("/conversations", response_model=CreateConversationResponse)
async def create_conversation(
    user: User = Depends(get_anonymous_user),
    db: AsyncSession = Depends(get_db),
) -> CreateConversationResponse:
    conversation = await conversations.create_for_user(db, user.id)
    await db.commit()
    await db.refresh(conversation)
    return CreateConversationResponse(id=conversation.id, title=conversation.title)


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=MessageListResponse,
)
async def get_messages(
    conversation_id: str,
    user: User = Depends(get_anonymous_user),
    db: AsyncSession = Depends(get_db),
) -> MessageListResponse:
    conversation = await conversations.get_for_user(db, conversation_id, user.id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="会话不存在")

    items = await messages.list_for_conversation(db, conversation_id)
    return MessageListResponse(
        messages=[
            MessageItem(
                role=item.role,
                content=item.content,
                sources=item.sources.get("items") if item.sources else None,
                sequence=item.sequence,
                created_at=item.created_at,
            )
            for item in items
        ]
    )


@router.post("/chat", response_model=PdfSearchChatResponse)
async def chat_pdf_search(
    req: PdfSearchChatRequest,
    user: User = Depends(get_anonymous_user),
    db: AsyncSession = Depends(get_db),
) -> PdfSearchChatResponse:
    conversation_id = req.conversation_id
    if not conversation_id:
        conversation = await conversations.create_for_user(db, user.id)
        await db.commit()
        await db.refresh(conversation)
        conversation_id = conversation.id
    else:
        conversation = await conversations.get_for_user(db, conversation_id, user.id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="会话不存在")

    existing_messages = await messages.list_for_conversation(db, conversation_id)
    next_sequence = max((item.sequence for item in existing_messages), default=-1) + 1
    history_dicts = [
        {"role": item.role, "content": item.content}
        for item in existing_messages
    ]

    messages.add_message(
        db,
        conversation_id=conversation_id,
        role="user",
        content=req.message,
        sequence=next_sequence,
    )
    if next_sequence == 0:
        conversation.title = req.message[:50]
    conversation.updated_at = func.now()
    await db.commit()

    service = get_pdf_search_service()
    result = await asyncio.to_thread(
        service.chat, req.message, conversation_id, history_dicts
    )

    messages.add_message(
        db,
        conversation_id=conversation_id,
        role="assistant",
        content=result["reply"],
        sources={"items": result["sources"]},
        sequence=next_sequence + 1,
    )
    conversation.updated_at = func.now()
    await db.commit()

    return PdfSearchChatResponse(
        reply=result["reply"],
        conversation_id=conversation_id,
        sources=result["sources"],
    )
```

会话列表和历史读取都通过当前用户 ID 限定数据范围；跨用户会话统一返回 404。用户消息先提交，再调用 RAG，避免数据库事务覆盖模型生成等待时间。
### 5.4 更新 `src/demos/pdf_search/service.py`

当前 `PdfSearchService` 在初始化时就创建了内存历史链。修改 `chat` 方法，使它优先使用传入的持久化历史：

```python
def chat(
    self, message: str, conversation_id: str, history_messages: list[dict] | None = None
) -> dict[str, Any]:
    """处理一次追问；历史项包含 role 和 content。"""
    if history_messages:
        from langchain_core.messages import AIMessage, HumanMessage

        lc_messages = []
        for item in history_messages:
            if item["role"] == "user":
                lc_messages.append(HumanMessage(content=item["content"]))
            elif item["role"] == "assistant":
                lc_messages.append(AIMessage(content=item["content"]))

        result = self._rag_chain.invoke(
            {"input": message, "chat_history": lc_messages}
        )
    else:
        result = self._conversation.invoke(
            {"input": message},
            config={"configurable": {"session_id": conversation_id}},
        )

    sources = sorted(
        {
            str(document.metadata.get("source") or "未知来源")
            for document in result.get("context", [])
        }
    )
    return {"reply": result["answer"], "sources": sources}
```

### 5.5 验证

```powershell
uv run python -m compileall src
```

---
## 步骤 6：实现过期清理与 lifespan

**目标**：后台循环属于应用服务层；删除用户数据的 SQL 操作留在 users repository。

### 6.1 在 `src/tasks/anonymous_user_cleanup.py` 创建清理循环

```python
"""匿名访客过期清理后台任务。"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from db.repositories.users import delete_inactive_users
from db.session import async_session_factory

logger = logging.getLogger(__name__)
CLEANUP_INTERVAL_SECONDS = 24 * 3600
INACTIVE_DAYS = 365


async def cleanup_once() -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(days=INACTIVE_DAYS)
    async with async_session_factory() as session:
        count = await delete_inactive_users(session, cutoff)
        await session.commit()
        return count


async def anonymous_user_cleanup_loop() -> None:
    logger.info("匿名用户清理循环已启动（间隔 %d 秒）", CLEANUP_INTERVAL_SECONDS)
    while True:
        try:
            await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)
            count = await cleanup_once()
            if count:
                logger.info("清理了 %d 个过期匿名用户", count)
        except asyncio.CancelledError:
            logger.info("清理循环已取消")
            raise
        except Exception:
            logger.exception("清理循环出错，将在下一个周期重试")
```

### 6.2 在 `src/main.py` 的 lifespan 中启动

从 `tasks.anonymous_user_cleanup` 导入循环；应用关闭时取消并等待后台任务退出：

```python
import asyncio
from contextlib import asynccontextmanager

from tasks.anonymous_user_cleanup import anonymous_user_cleanup_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 保留现有 AgentService 的创建和清理流程。
    agent_service = agent_service_factory()
    app.state.agent_service = agent_service
    cleanup_task = asyncio.create_task(
        anonymous_user_cleanup_loop(), name="anonymous-user-cleanup"
    )
    try:
        yield
    finally:
        cleanup_task.cancel()
        try:
            await cleanup_task
        except asyncio.CancelledError:
            pass
        finally:
            await agent_service.close()
```

如果没有数据库连接，清理循环记录异常并在下一个周期重试，不应让应用进程崩溃。

### 6.3 验证

```powershell
uv run python -c "from tasks.anonymous_user_cleanup import anonymous_user_cleanup_loop; print('cleanup OK')"
```

---
## 完成检查清单

全部 6 个步骤做完后，逐项确认：

- [ ] `pyproject.toml` 包含 `sqlalchemy[asyncio]`、`asyncpg`、`alembic`，且 `include` 含 `db*`、`utils*`、`tasks*`
- [ ] `src/db/base/`、`session.py`、`types/`、`models/` 和 `repositories/` 已按目标结构创建
- [ ] `src/utils/identity/token.py` 与 `deps.py` 已创建，匿名凭证和 Cookie 依赖可用
- [ ] `src/tasks/anonymous_user_cleanup.py` 已创建，清理循环可用
- [ ] `src/api/v1/routes/demo/pdf_search/schemas.py` 新增了会话/消息模型
- [ ] `src/api/v1/routes/demo/pdf_search/router.py` 包含会话列表/创建/历史/聊天四个端点
- [ ] `src/main.py` 在 lifespan 中启动了清理循环（或保留原有 lifespan 不变，清理暂不接入）
- [ ] `uv run python -m compileall src` 无错误
- [ ] 如果没有 PostgreSQL，已明确标注迁移和集成验证未执行

然后填写 `docs/design/2026-12-20-anonymous-chat-history-design/results/backend-persistence.md`，记录每步的实际操作和验证结果。

---

## 学习要点

| 步骤 | 你将学到 |
|------|----------|
| 1 | Python 项目依赖管理（uv add）、setuptools 包发现机制 |
| 2 | SQLAlchemy 2.x ORM：`mapped_column`、`Mapped` 类型注解、外键与级联、通用 UUID/JSON 类型及 PostgreSQL JSONB 方言变体、索引与唯一约束 |
| 3 | Alembic 迁移：`alembic init`、`env.py` 配置异步引擎、`--autogenerate` |
| 4 | FastAPI 依赖注入：`Depends`、Cookie 参数、`Response.set_cookie`；安全实践：凭证哈希存储 |
| 5 | 异步路由：`async/await`、`asyncio.to_thread()` 隔离同步调用、数据库会话管理 |
| 6 | FastAPI lifespan：`asynccontextmanager`、后台任务、`CancelledError` 优雅关闭 |