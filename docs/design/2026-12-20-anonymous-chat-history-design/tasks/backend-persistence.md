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
uv add sqlalchemy[asyncio] asyncpg alembic
```

这会把三个包写入 `pyproject.toml` 并更新 `uv.lock`。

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

## 步骤 2：编写数据库模型

**目标**：用 SQLAlchemy ORM 定义 `users`、`conversations`、`messages` 三张表及其关系。

### 2.1 创建 `src/db/__init__.py`

内容先留空或写一行注释：

```python
"""数据库访问层 —— 异步 SQLAlchemy 引擎、会话与 ORM 模型。"""
```

### 2.2 创建 `src/db/engine.py`

这个文件负责创建异步引擎和会话工厂，并提供 FastAPI 依赖注入函数。

```python
"""异步 SQLAlchemy 引擎与会话工厂。"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from core.config import settings

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncSession:
    """FastAPI 依赖：为每个请求提供独立的异步数据库会话。"""
    async with async_session_factory() as session:
        try:
            yield session
        finally:
            await session.close()
```

> **要点**：`expire_on_commit=False` 让提交后的对象仍然可读，避免异步上下文中的延迟加载问题。`get_db` 是一个异步生成器，FastAPI 用 `Depends(get_db)` 注入。

### 2.3 创建 `src/db/models.py`

```python
"""ORM 模型 —— users、conversations、messages。"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import ForeignKey, Index, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _new_uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=_new_uuid
    )
    anonymous_token_hash: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(default=_utcnow)

    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=_new_uuid
    )
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(512), default="新会话")
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=_utcnow)

    user: Mapped["User"] = relationship(back_populates="conversations")
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.sequence",
    )

    __table_args__ = (
        Index("ix_conversations_user_updated", "user_id", "updated_at"),
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=_new_uuid
    )
    conversation_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # user | assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sources: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    sequence: Mapped[int] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")

    __table_args__ = (
        UniqueConstraint("conversation_id", "sequence", name="uq_message_sequence"),
    )
```

> **要点**：
> - `UUID(as_uuid=False)` 把 UUID 存为字符串，避免 PostgreSQL `uuid` 类型在某些驱动下的兼容问题。
> - `ondelete="CASCADE"` 在数据库层面级联删除；`cascade="all, delete-orphan"` 让 SQLAlchemy 在会话层也追踪级联。
> - `JSONB` 用于助手消息的 PDF 来源列表。
> - `Base` 是所有模型的基类，Alembic 用它自动发现表结构。

### 2.4 验证

```powershell
uv run python -c "from db.models import User, Conversation, Message, Base; print('models OK, tables:', list(Base.metadata.tables.keys()))"
```

应该输出：`models OK, tables: ['users', 'conversations', 'messages']`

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
from db.models import Base
from core.config import settings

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

## 步骤 4：实现匿名身份与 Cookie 中间件

**目标**：每个请求进入时，读取 Cookie 中的匿名凭证，映射到数据库用户；首次访问时创建用户并签发 Cookie。

### 4.1 创建 `src/db/user_service.py`

```python
"""匿名用户身份服务 —— 凭证签发、哈希、查找与创建。"""

import hashlib
import secrets
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import User


ANONYMOUS_COOKIE_NAME = "anon_id"
ANONYMOUS_COOKIE_MAX_AGE_SECONDS = 365 * 24 * 3600  # 一年


def generate_anonymous_token() -> str:
    """生成 256 位高熵随机凭证。"""
    return secrets.token_hex(32)


def hash_token(token: str) -> str:
    """SHA-256 哈希，数据库只存哈希值。"""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def get_or_create_user(db: AsyncSession, token_hash: str) -> User:
    """按凭证哈希查找用户；不存在时创建新用户并立刻刷新到数据库以获取 ID。"""
    result = await db.execute(
        select(User).where(User.anonymous_token_hash == token_hash)
    )
    user = result.scalar_one_or_none()
    if user is not None:
        user.last_seen_at = datetime.now(timezone.utc)
        return user

    user = User(anonymous_token_hash=token_hash)
    db.add(user)
    await db.flush()
    return user
```

### 4.2 创建 FastAPI 依赖 `src/api/deps.py`

```python
"""FastAPI 公共依赖 —— 匿名用户识别与会话注入。"""

from fastapi import Cookie, Depends, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from db.engine import get_db
from db.models import User
from db.user_service import (
    ANONYMOUS_COOKIE_NAME,
    ANONYMOUS_COOKIE_MAX_AGE_SECONDS,
    generate_anonymous_token,
    get_or_create_user,
    hash_token,
)


async def get_anonymous_user(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    anon_id: str | None = Cookie(default=None, alias=ANONYMOUS_COOKIE_NAME),
) -> User:
    """识别当前请求的匿名用户，首次访问时创建身份并设置 Cookie。

    用作 FastAPI 路由依赖，自动注入当前匿名用户对象。
    """
    token = anon_id or generate_anonymous_token()

    if not anon_id:
        # 首次访问：签发新 Cookie
        response.set_cookie(
            key=ANONYMOUS_COOKIE_NAME,
            value=token,
            max_age=ANONYMOUS_COOKIE_MAX_AGE_SECONDS,
            httponly=True,
            samesite="lax",
            secure=False,  # 本地开发用 HTTP；生产环境改为 True
        )

    user = await get_or_create_user(db, hash_token(token))

    # 每次活动续期 Cookie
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

> **要点**：
> - `Cookie(default=None)` 从请求中读取名为 `anon_id` 的 Cookie。
> - 首次访问时 Cookie 不存在，生成新凭证并 `set_cookie`。
> - 每次请求都续期 Cookie 的 `max_age`，实现"活动即续期"。
> - 生产环境要把 `secure=False` 改为 `secure=True`。

### 4.3 验证

```powershell
uv run python -c "from api.deps import get_anonymous_user; print('deps OK')"
```

---

## 步骤 5：实现会话 API

**目标**：在现有 PDF Search 路由中增加会话列表、创建、历史读取接口，改造聊天接口为持久化。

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

### 5.2 改造 `src/api/v1/routes/demo/pdf_search/router.py`

完整替换为以下内容（保留原有 `/chat` 行为并向持久化迁移）：

```python
"""PDF Search HTTP 路由 —— 会话管理、历史读取与持久化问答。"""

import asyncio
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_anonymous_user
from api.v1.routes.demo.pdf_search.schemas import (
    ConversationItem,
    ConversationListResponse,
    CreateConversationResponse,
    MessageItem,
    MessageListResponse,
    PdfSearchChatRequest,
    PdfSearchChatResponse,
)
from db.engine import get_db
from db.models import Conversation, Message, User
from demos.pdf_search.service import get_pdf_search_service

router = APIRouter()


# ── 会话列表 ──────────────────────────────────────────────

@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(
    user: User = Depends(get_anonymous_user),
    db: AsyncSession = Depends(get_db),
) -> ConversationListResponse:
    """返回当前匿名用户的会话列表，按最近更新时间倒序。"""
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc())
    )
    conversations = result.scalars().all()
    return ConversationListResponse(
        conversations=[
            ConversationItem(
                id=c.id,
                title=c.title,
                created_at=c.created_at,
                updated_at=c.updated_at,
            )
            for c in conversations
        ]
    )


# ── 创建会话 ──────────────────────────────────────────────

@router.post("/conversations", response_model=CreateConversationResponse)
async def create_conversation(
    user: User = Depends(get_anonymous_user),
    db: AsyncSession = Depends(get_db),
) -> CreateConversationResponse:
    """为当前匿名用户创建一个空会话。"""
    conversation = Conversation(user_id=user.id)
    db.add(conversation)
    await db.commit()
    await db.refresh(conversation)
    return CreateConversationResponse(id=conversation.id, title=conversation.title)


# ── 读取历史 ──────────────────────────────────────────────

@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=MessageListResponse,
)
async def get_messages(
    conversation_id: str,
    user: User = Depends(get_anonymous_user),
    db: AsyncSession = Depends(get_db),
) -> MessageListResponse:
    """读取指定会话的历史消息（需验证归属）。"""
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()

    if conversation is None or conversation.user_id != user.id:
        raise HTTPException(status_code=404, detail="会话不存在")

    messages_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.sequence)
    )
    messages = messages_result.scalars().all()

    return MessageListResponse(
        messages=[
            MessageItem(
                role=m.role,
                content=m.content,
                sources=m.sources.get("items") if m.sources else None,
                sequence=m.sequence,
                created_at=m.created_at,
            )
            for m in messages
        ]
    )


# ── 聊天（持久化版）──────────────────────────────────────

@router.post("/chat", response_model=PdfSearchChatResponse)
async def chat_pdf_search(
    req: PdfSearchChatRequest,
    user: User = Depends(get_anonymous_user),
    db: AsyncSession = Depends(get_db),
) -> PdfSearchChatResponse:
    """基于 PDF 检索回答问题，持久化消息历史。"""
    conversation_id = req.conversation_id

    # 没有会话 ID 时自动创建
    if not conversation_id:
        conversation = Conversation(user_id=user.id)
        db.add(conversation)
        await db.commit()
        await db.refresh(conversation)
        conversation_id = conversation.id
    else:
        # 验证归属
        result = await db.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        )
        conversation = result.scalar_one_or_none()
        if conversation is None or conversation.user_id != user.id:
            raise HTTPException(status_code=404, detail="会话不存在")

    # 读取当前会话的已有消息（用于 RAG 上下文）
    messages_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.sequence)
    )
    existing_messages = messages_result.scalars().all()

    # 确定用户消息的序号
    next_sequence = (
        max((m.sequence for m in existing_messages), default=-1) + 1
    )

    # 保存用户消息
    user_message = Message(
        conversation_id=conversation_id,
        role="user",
        content=req.message,
        sequence=next_sequence,
    )
    db.add(user_message)

    # 更新会话标题（取首条用户问题的前 50 字）
    if next_sequence == 0:
        conversation.title = req.message[:50]
    conversation.updated_at = func.now()

    await db.commit()

    # 调用 RAG 服务（同步调用放在线程中）
    service = get_pdf_search_service()
    result = await asyncio.to_thread(
        service.chat, req.message, conversation_id
    )

    # 保存助手回答
    assistant_message = Message(
        conversation_id=conversation_id,
        role="assistant",
        content=result["reply"],
        sources={"items": result["sources"]},
        sequence=next_sequence + 1,
    )
    db.add(assistant_message)
    conversation.updated_at = func.now()
    await db.commit()

    return PdfSearchChatResponse(
        reply=result["reply"],
        conversation_id=conversation_id,
        sources=result["sources"],
    )
```

> **要点**：
> - `get_anonymous_user` 依赖自动从 Cookie 解析用户，路由只需声明 `user: User = Depends(...)`。
> - 会话归属检查：查出的会话 `user_id` 必须与当前用户一致，否则 404。
> - 消息的 `sequence` 字段从已有消息的最大序号 +1 开始，保证有序。
> - `asyncio.to_thread()` 把同步 RAG 调用放到线程池，避免阻塞事件循环。

### 5.3 改造 `src/demos/pdf_search/service.py`

当前 `PdfSearchService` 在初始化时就创建了内存历史链。现在需要把历史从数据库读取后注入。修改 `chat` 方法：

```python
def chat(
    self, message: str, conversation_id: str, history_messages: list[dict] | None = None
) -> dict[str, Any]:
    """处理一次追问。

    history_messages 是当前会话已持久化的消息列表，每项含 role/content。
    如果不传，RAG 链使用其内置的 InMemoryChatHistoryStore。
    """
    # 如果有持久化历史，用消息列表手动构造上下文
    if history_messages:
        from langchain_core.messages import HumanMessage, AIMessage

        lc_messages = []
        for m in history_messages:
            if m["role"] == "user":
                lc_messages.append(HumanMessage(content=m["content"]))
            elif m["role"] == "assistant":
                lc_messages.append(AIMessage(content=m["content"]))

        # 直接调用 RAG 链，显式传入聊天历史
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

然后更新路由中调用处，传入持久化历史：

```python
# 在 chat_pdf_search 路由中，调用 RAG 前
history_dicts = [
    {"role": m.role, "content": m.content}
    for m in existing_messages
]

result = await asyncio.to_thread(
    service.chat, req.message, conversation_id, history_dicts
)
```

> **简化方案**：如果你不想改动 service 内部逻辑，可以先保持路由中的现有 `service.chat(message, conversation_id)` 调用不变，数据库持久化仅用于存储和读取历史，RAG 链暂时继续用内存历史。这样改动最小，可以等后续 `backend-tests` 任务时再迁移 RAG 上下文来源。

### 5.4 验证

```powershell
uv run python -m compileall src
```

---

## 步骤 6：实现过期清理与 lifespan

**目标**：应用启动后在后台定时清理一年未活动的匿名用户。

### 6.1 创建 `src/db/cleanup.py`

```python
"""匿名用户过期清理 —— 删除最近活动时间超过一年的记录。"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select

from db.engine import async_session_factory
from db.models import User

logger = logging.getLogger(__name__)

CLEANUP_INTERVAL_SECONDS = 24 * 3600  # 每天执行一次
INACTIVE_DAYS = 365


async def _cleanup_once() -> int:
    """删除 last_seen_at 早于一年的匿名用户，返回删除数量。"""
    cutoff = datetime.now(timezone.utc) - timedelta(days=INACTIVE_DAYS)

    async with async_session_factory() as session:
        # 先查出待删除用户的 ID（避免连表删除时的并发问题）
        result = await session.execute(
            select(User.id).where(User.last_seen_at < cutoff)
        )
        stale_ids = [row[0] for row in result.fetchall()]

        if not stale_ids:
            return 0

        # 逐批删除（用户外键的 ON DELETE CASCADE 会自动清理会话和消息）
        deleted = 0
        for user_id in stale_ids:
            await session.execute(delete(User).where(User.id == user_id))
            deleted += 1

        await session.commit()
        return deleted


async def cleanup_loop() -> None:
    """后台清理循环 —— 每天运行一次，应用关闭时退出。"""
    logger.info("匿名用户清理循环已启动（间隔 %d 秒）", CLEANUP_INTERVAL_SECONDS)
    while True:
        try:
            await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)
            count = await _cleanup_once()
            if count:
                logger.info("清理了 %d 个过期匿名用户", count)
        except asyncio.CancelledError:
            logger.info("清理循环已取消")
            break
        except Exception:
            logger.exception("清理循环出错，将在下一个周期重试")
```

### 6.2 在 `src/main.py` 的 lifespan 中启动

找到 lifespan 函数（或 `create_app`），在应用启动时创建清理任务，关闭时取消。如果你还没有显式的 lifespan，可以这样加：

```python
import asyncio
from contextlib import asynccontextmanager
from db.cleanup import cleanup_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动清理任务
    cleanup_task = asyncio.create_task(cleanup_loop())
    try:
        yield
    finally:
        cleanup_task.cancel()
        try:
            await cleanup_task
        except asyncio.CancelledError:
            pass
```

然后把 `FastAPI(lifespan=lifespan)` 传给应用工厂。

> **注意**：如果没有数据库连接，清理循环会在日志中报错但不会崩溃应用。

### 6.3 验证

```powershell
uv run python -c "from db.cleanup import cleanup_loop; print('cleanup OK')"
```

---

## 完成检查清单

全部 6 个步骤做完后，逐项确认：

- [ ] `pyproject.toml` 包含 `sqlalchemy[asyncio]`、`asyncpg`、`alembic`，且 `include` 含 `db*`
- [ ] `src/db/__init__.py`、`engine.py`、`models.py`、`user_service.py`、`cleanup.py` 已创建
- [ ] `src/api/deps.py` 已创建，`get_anonymous_user` 可用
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
| 2 | SQLAlchemy 2.x ORM：`mapped_column`、`Mapped` 类型注解、外键与级联、JSONB、索引与唯一约束 |
| 3 | Alembic 迁移：`alembic init`、`env.py` 配置异步引擎、`--autogenerate` |
| 4 | FastAPI 依赖注入：`Depends`、Cookie 参数、`Response.set_cookie`；安全实践：凭证哈希存储 |
| 5 | 异步路由：`async/await`、`asyncio.to_thread()` 隔离同步调用、数据库会话管理 |
| 6 | FastAPI lifespan：`asynccontextmanager`、后台任务、`CancelledError` 优雅关闭 |