# backend-persistence 实施结果

- 任务 ID：backend-persistence
- 设计标识：2026-12-20-anonymous-chat-history-design
- 实施日期：2026-12-21
- 状态：succeeded（PostgreSQL 集成未验证）

## 变更文件

### 新文件

| 路径 | 说明 |
| --- | --- |
| `src/db/__init__.py` | 数据库层公开 API |
| `src/db/engine.py` | 异步 SQLAlchemy Engine、Session 工厂与依赖生成器 |
| `src/db/models.py` | ORM 模型：`users`、`conversations`、`messages` 三表，含外键、索引、级联删除约束 |
| `src/core/auth.py` | 匿名 Cookie 签发/解析/哈希；`get_or_create_user` 按 SHA-256 哈希识别并续期 |
| `src/core/cleanup.py` | 每日清理循环：按 `last_seen_at` + 365 天级联删除过期匿名用户 |
| `alembic.ini` | Alembic 迁移配置（异步 PostgreSQL） |
| `migrations/env.py` | 异步迁移环境，从 `DATABASE_URL` 读取连接 |
| `migrations/script.py.mako` | 迁移模板 |
| `migrations/versions/0001_anonymous_chat.py` | 首版迁移：创建三表及索引/唯一约束 |

### 修改文件

| 路径 | 变更 |
| --- | --- |
| `pyproject.toml` | 增加 `alembic`、`asyncpg`、`sqlalchemy[asyncio]` 依赖；`db*` 包加入 setuptools 发现 |
| `src/core/config.py` | 新增 `database_url`、`database_pool_size`、`cookie_name`、`cookie_max_age_days`、`cookie_samesite`、`use_https`、`cleanup_interval_hours`、`cleanup_inactive_days`、`cors_allow_origins` 配置项 |
| `src/core/dependencies.py` | 新增 `get_db_session` 和 `get_anonymous_user` 依赖 |
| `src/main.py` | lifespan 中启动清理循环与 Engine 释放；CORS 凭证策略按显式来源列表启用 |
| `src/api/v1/routes/demo/pdf_search/schemas.py` | 新增 `ConversationItem`、`ConversationListResponse`、`ConversationCreateResponse`、`MessageItem`、`MessagesResponse` 模型 |
| `src/api/v1/routes/demo/pdf_search/router.py` | 新增 `GET /conversations`、`POST /conversations`、`GET /conversations/{id}/messages`；聊天端点改为异步并持久化历史 |
| `src/demos/pdf_search/service.py` | 移除 `InMemoryChatHistoryStore`；新增 `build_chat_history` 和 `chat_with_history`；保留旧 `chat` 兼容方法 |

## 验证命令及输出

### 编译验证

```
uv run python -m compileall src
```
结果：**PASSED** — 所有源文件编译成功，无 ImportError。

### Alembic 迁移 SQL 生成（离线模式）

```
$env:DATABASE_URL="postgresql+asyncpg://test:test@localhost:5432/testdb"
uv run alembic upgrade head --sql
```
生成的 SQL 创建了 `users`（含 `anonymous_token_hash` 唯一索引）、`conversations`（含 `user_id` 外键 + `(user_id, updated_at)` 索引）、`messages`（含 `conversation_id` 外键 + `(conversation_id, sequence)` 唯一约束）三张表。结果：**PASSED**。

### 现有测试套件

```
uv run python -m pytest tests/ -v
```
结果：**3 passed** — 全部通过，无回归。

## 未验证项

- **PostgreSQL 在线迁移**：`uv run alembic upgrade head`（连接实际 PostgreSQL）未执行——本机没有 PostgreSQL 监听或 `psql`，也无可用 `DATABASE_URL`。
- **数据库集成验收**：匿名用户创建、Cookie 签发/续期、会话 CRUD、归属校验、RAG 历史持久化、清理循环——均需 PostgreSQL 测试库；本任务无可用数据库环境，标为**未验证**。
- **迁移由后端测试任务 `backend-tests` 覆盖**，本任务不修改测试文件。

## 范围确认

- 修改限于 `D:\LM\lm-agent` 仓库。
- 未修改 `D:\LM\lm-project\front\qiankun` 或 `tests/` 目录。
- 通用 `/api/v1/chat` 和 SSE 未改动。
- `InMemoryChatHistoryStore` 保留供其他用途。