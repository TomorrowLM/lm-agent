# 补齐匿名会话 API 与持久化验收测试（人工执行）

- 需求：2026-12-20-anonymous-chat-history-design
- 任务：backend-tests
- 执行方式：**人工**，在 backend-persistence 完成后执行

---

## 前提

1. `backend-persistence` 的 6 个步骤已全部完成。
2. 先阅读 `docs/design/2026-12-20-anonymous-chat-history-design/results/backend-persistence.md` 了解实际实现细节。
3. 建议准备一个专用 PostgreSQL 测试库（不与开发/生产共用）。没有的话，只跑不依赖数据库的单元测试，并在结果中标注集成测试未验证。

## 步骤 1：创建测试基础设施

### 1.1 创建 `tests/conftest.py`（如果还不存在）

```python
"""pytest 共享 fixtures —— 测试数据库与 HTTP 客户端。"""

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

import db.models  # noqa: F401 — 导入全部模型，注册到 Base.metadata
from core.config import settings
from db.base import Base

# 用环境变量 TEST_DATABASE_URL，没有则跳过数据库测试
TEST_DATABASE_URL = settings.database_url  # 可改为专门的测试库 URL


@pytest_asyncio.fixture
async def db_engine():
    """创建测试用异步引擎，建表后 yield，测试结束删表。"""
    if not TEST_DATABASE_URL:
        pytest.skip("没有配置测试数据库 URL")

    engine = create_async_engine(TEST_DATABASE_URL)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine):
    """每个测试一个独立事务，结束后回滚。"""
    session_factory = async_sessionmaker(db_engine, class_=AsyncSession)
    async with session_factory() as session:
        async with session.begin():
            yield session
            await session.rollback()


@pytest_asyncio.fixture
async def client():
    """不依赖数据库的 HTTP 测试客户端。"""
    from main import create_app

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
```

### 1.2 创建 `tests/test_anonymous_persistence.py`

## 步骤 2：编写匿名身份测试

```python
"""测试匿名 Cookie 的签发、复用和隔离。"""
import pytest


class TestAnonymousIdentity:
    """匿名身份 Cookie 测试。"""

    @pytest.mark.anyio
    async def test_first_request_issues_cookie(self, client):
        """首次访问会话列表时返回 Set-Cookie。"""
        res = await client.get("/api/v1/demo/pdf-search/conversations")
        assert res.status_code == 200
        assert "set-cookie" in res.headers
        cookie = res.headers["set-cookie"]
        assert "anon_id=" in cookie
        assert "HttpOnly" in cookie
        assert "SameSite=lax" in cookie.lower()

    @pytest.mark.anyio
    async def test_same_cookie_same_identity(self, client):
        """相同 Cookie 返回相同的会话列表（同一用户）。"""
        res1 = await client.get("/api/v1/demo/pdf-search/conversations")
        cookie = res1.headers["set-cookie"]

        # 第二次请求携带相同 Cookie
        res2 = await client.get(
            "/api/v1/demo/pdf-search/conversations",
            headers={"Cookie": cookie.split(";")[0]},
        )
        assert res2.status_code == 200
        # 同一用户，列表一致（都是空列表或相同会话）
        assert res1.json() == res2.json()
```

## 步骤 3：编写会话 API 测试

```python
class TestConversationAPI:
    """会话列表、创建、历史读取。"""

    @pytest.mark.anyio
    async def test_create_and_list_conversations(self, client):
        """创建两个会话后列表包含它们且按更新时间倒序。"""
        # 先获取 Cookie
        res = await client.get("/api/v1/demo/pdf-search/conversations")
        cookie = res.headers["set-cookie"]
        headers = {"Cookie": cookie.split(";")[0]}

        # 创建会话 A
        res_a = await client.post(
            "/api/v1/demo/pdf-search/conversations", headers=headers
        )
        assert res_a.status_code == 200
        conv_a_id = res_a.json()["id"]

        # 创建会话 B
        res_b = await client.post(
            "/api/v1/demo/pdf-search/conversations", headers=headers
        )
        assert res_b.status_code == 200
        conv_b_id = res_b.json()["id"]

        assert conv_a_id != conv_b_id

        # 列表包含两个并倒序
        res_list = await client.get(
            "/api/v1/demo/pdf-search/conversations", headers=headers
        )
        conversations = res_list.json()["conversations"]
        assert len(conversations) == 2
        # B 后创建，排在前面
        assert conversations[0]["id"] == conv_b_id

    @pytest.mark.anyio
    async def test_new_user_empty_list(self, client):
        """新用户会话列表为空。"""
        res = await client.get("/api/v1/demo/pdf-search/conversations")
        assert res.status_code == 200
        assert res.json()["conversations"] == []
```

## 步骤 4：编写归属隔离测试

```python
class TestOwnershipIsolation:
    """跨用户访问拒绝。"""

    @pytest.mark.anyio
    async def test_cannot_access_other_user_conversation(self, client):
        """用户 A 的会话不能被用户 B 访问。"""
        # 用户 A 创建会话
        res_a = await client.get("/api/v1/demo/pdf-search/conversations")
        cookie_a = res_a.headers["set-cookie"]
        headers_a = {"Cookie": cookie_a.split(";")[0]}

        res_conv = await client.post(
            "/api/v1/demo/pdf-search/conversations", headers=headers_a
        )
        conv_id = res_conv.json()["id"]

        # 用户 B 尝试访问
        res_b = await client.get("/api/v1/demo/pdf-search/conversations")
        cookie_b = res_b.headers["set-cookie"]
        headers_b = {"Cookie": cookie_b.split(";")[0]}

        res = await client.get(
            f"/api/v1/demo/pdf-search/conversations/{conv_id}/messages",
            headers=headers_b,
        )
        assert res.status_code == 404

    @pytest.mark.anyio
    async def test_cannot_chat_in_other_user_conversation(self, client):
        """用户 A 的会话不能被用户 B 用来发消息。"""
        res_a = await client.get("/api/v1/demo/pdf-search/conversations")
        cookie_a = res_a.headers["set-cookie"]
        headers_a = {"Cookie": cookie_a.split(";")[0]}

        res_conv = await client.post(
            "/api/v1/demo/pdf-search/conversations", headers=headers_a
        )
        conv_id = res_conv.json()["id"]

        res_b = await client.get("/api/v1/demo/pdf-search/conversations")
        cookie_b = res_b.headers["set-cookie"]
        headers_b = {"Cookie": cookie_b.split(";")[0]}

        res = await client.post(
            "/api/v1/demo/pdf-search/chat",
            json={"message": "hello", "conversation_id": conv_id},
            headers=headers_b,
        )
        assert res.status_code == 404
```

## 步骤 5：编写消息持久化测试（需数据库）

```python
@pytest.mark.skipif(
    "not config.getoption('--db')",
    reason="需要 --db 标志和 PostgreSQL 测试库",
)
class TestMessagePersistence:
    """消息存储和历史读取（依赖 PostgreSQL）。"""

    @pytest.mark.anyio
    async def test_messages_persisted_and_ordered(self, db_session, client):
        """消息按 sequence 顺序存储并可读取。"""
        # 创建用户和会话（直接写库）
        from db.models import User, Conversation, Message

        user = User(
            id="00000000-0000-0000-0000-000000000001",
            anonymous_token_hash="test-hash-1",
        )
        conv = Conversation(
            id="00000000-0000-0000-0000-000000000002",
            user_id="00000000-0000-0000-0000-000000000001",
            title="测试会话",
        )
        db_session.add_all([user, conv])
        await db_session.flush()

        # 写两条消息
        msg1 = Message(
            conversation_id="00000000-0000-0000-0000-000000000002",
            role="user",
            content="问题一",
            sequence=0,
        )
        msg2 = Message(
            conversation_id="00000000-0000-0000-0000-000000000002",
            role="assistant",
            content="回答一",
            sources={"items": ["source.pdf"]},
            sequence=1,
        )
        db_session.add_all([msg1, msg2])
        await db_session.commit()

        # 通过 API 读取
        # （需要设置对应 Cookie，这里验证数据库层）
        from sqlalchemy import select

        result = await db_session.execute(
            select(Message)
            .where(Message.conversation_id == "00000000-0000-0000-0000-000000000002")
            .order_by(Message.sequence)
        )
        messages = result.scalars().all()
        assert len(messages) == 2
        assert messages[0].content == "问题一"
        assert messages[1].sources == {"items": ["source.pdf"]}
```

## 步骤 6：编写过期清理测试（需数据库）

```python
    @pytest.mark.anyio
    async def test_cleanup_removes_stale_users(self, db_session):
        """超过一年的用户被清理，活跃用户保留。"""
        from datetime import datetime, timedelta, timezone
        from db.models import User, Conversation
        from core.cleanup import _cleanup_once

        # 过期用户（400 天前）
        stale_user = User(
            id="00000000-0000-0000-0000-000000000003",
            anonymous_token_hash="stale-hash",
            last_seen_at=datetime.now(timezone.utc) - timedelta(days=400),
        )
        stale_conv = Conversation(
            id="00000000-0000-0000-0000-000000000004",
            user_id="00000000-0000-0000-0000-000000000003",
        )
        db_session.add_all([stale_user, stale_conv])

        # 活跃用户
        active_user = User(
            id="00000000-0000-0000-0000-000000000005",
            anonymous_token_hash="active-hash",
            last_seen_at=datetime.now(timezone.utc),
        )
        db_session.add(active_user)
        await db_session.commit()

        deleted = await _cleanup_once()
        assert deleted >= 1

        # 确认过期用户已删除
        from sqlalchemy import select
        result = await db_session.execute(
            select(User).where(User.id == "00000000-0000-0000-0000-000000000003")
        )
        assert result.scalar_one_or_none() is None

        # 活跃用户仍在
        result = await db_session.execute(
            select(User).where(User.id == "00000000-0000-0000-0000-000000000005")
        )
        assert result.scalar_one_or_none() is not None
```

## 步骤 7：运行与记录

### 运行所有测试

```powershell
# 不依赖数据库的测试
uv run pytest tests/test_anonymous_persistence.py -v

# 如果配置了测试数据库，加 --db 标志跑集成测试
uv run pytest tests/test_anonymous_persistence.py -v --db
```

### 记录结果

完成后填写 `docs/design/2026-12-20-anonymous-chat-history-design/results/backend-tests.md`：

```markdown
# 匿名会话 API 与持久化验收测试 实现结果

- 需求标识：2026-12-20-anonymous-chat-history-design
- 任务：backend-tests
- 记录时间：（填写日期）

## 实现内容

在 tests/test_anonymous_persistence.py 中新增了匿名身份、会话归属、消息持久化和过期清理测试。

## 文件变更

| 文件 | 变更内容 |
| --- | --- |
| tests/conftest.py | 新增测试数据库引擎、会话和 HTTP 客户端 fixtures |
| tests/test_anonymous_persistence.py | 新增 4 个测试类，覆盖身份 Cookie、会话 API、归属隔离和持久化 |

## 验证结果

- `uv run pytest tests/test_anonymous_persistence.py -v`：（记录实际输出）
- PostgreSQL 集成测试：（运行 / 未运行，原因）

## 未覆盖部分

- 真实 LLM 调用的 RAG 回答持久化（需要 API Key，不包含在自动化测试中）
- （其他未覆盖项）
```

---

## 学习要点

| 步骤 | 你将学到 |
|------|----------|
| 1 | pytest fixtures、`pytest_asyncio`、异步 HTTP 测试客户端 |
| 2 | Cookie 断言、`httpx.AsyncClient` 的 Cookie 传递 |
| 3 | API 集成测试的请求构造和响应断言 |
| 4 | 安全测试：验证跨用户隔离 |
| 5 | 数据库集成测试：直接写库验证 ORM，再通过 API 验证读取 |
| 6 | 清理逻辑测试：时间相关的数据边界 |