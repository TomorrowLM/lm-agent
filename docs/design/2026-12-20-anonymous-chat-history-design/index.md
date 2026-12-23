# 匿名用户多会话与聊天历史持久化 需求与现状调研

- 需求标识：2026-12-20-anonymous-chat-history-design
- 流程：standard
- 节点：需求与现状调研（discovery）
- 调研日期：2026-12-21

## 背景与目标

当前 PDF 检索聊天 Demo 只依赖后端进程内存保存历史，也没有匿名用户、会话列表或历史恢复能力。后端重启后历史丢失；不同窗口无法可靠地识别为同一访客并选择继续哪段会话。

本需求为没有登录功能的 PDF 检索聊天 Demo 增加匿名访客身份、多会话管理和 PostgreSQL 持久化。当前 lm-spec 实施范围只包含 `lm-agent` 后端；前端会话列表与切换界面暂缓，留待前端仓库单独规划。后端 API 仍按未来前端读取、创建、选择会话设计。

## 现状

- PDF Search API 只有 `POST /api/v1/demo/pdf-search/chat`；请求接受可选 `conversation_id`，响应返回 `reply`、`conversation_id` 和 `sources`。见 `src/api/v1/routes/demo/pdf_search/router.py` 与 `schemas.py`。
- PDF 搜索服务通过单例复用 RAG 链，但会话历史由 `InMemoryChatHistoryStore` 按会话 ID 保存在进程内存。见 `src/demos/pdf_search/service.py` 与 `src/memory/chat_history.py`。
- 当前前端页面有一个聊天窗口和共享 `conversation_id` 的本地逻辑，没有服务端会话列表或历史加载。见 `lm-project/front/qiankun/packages/ai/src/pages/pdf-search-chat/index.tsx`；本需求不改该前端仓库。
- 后端当前没有 SQLAlchemy、PostgreSQL 驱动或 Alembic 依赖，也没有数据库连接配置。见 `pyproject.toml` 与 `src/core/config.py`。
- 项目路线文档列出 SQLAlchemy 2.x 与 Alembic，并将 PostgreSQL 定位为真实多用户或生产场景的持久化方案。见 `docs/steps.md` 的技术栈表与“可选阶段 8.5”。本需求已确认直接采用 PostgreSQL。

## 范围

- 本次包含：
  - 后端为匿名访客签发高熵、不可由前端 JavaScript 读取的持久 Cookie，并将 Cookie 映射到数据库中的匿名用户记录；不增加登录和个人资料功能。
  - 使用 PostgreSQL 保存匿名用户、会话和消息。概念关系为 `users` → `conversations` → `messages`；表为所有用户共享，通过外键字段区分归属。
  - 提供创建会话、列出当前匿名用户会话、读取指定会话历史以及向指定会话发送消息的后端能力。
  - 每次读取和写入会话时验证会话归属；其他匿名用户不能访问不属于自己的会话。
  - 将 PDF Search RAG 的上下文历史改为从持久化消息读取，并持久化用户消息、助手回答和来源。
  - Cookie 和访客数据在最近活动满一年后过期；定时清理过期匿名用户及其关联会话、消息。
- 本次不做：
  - 前端会话列表、创建/切换交互和历史恢复界面；前端仓库与本设计所在仓库不同，用户决定暂缓登记前端任务。
  - 登录、注册、账号恢复、跨浏览器或跨设备身份同步。
  - 通用 `/api/v1/chat` 或 SSE 聊天功能改造；本需求聚焦 PDF Search Demo。
  - 向量索引迁移、向量数据库替换、跨会话长期记忆或用户画像。
  - 会话删除、批量清理和数据导出；清理仅按一年无活动策略执行。

## 约束与依赖

- 身份方案：由后端生成随机匿名凭证，通过 Cookie 保存；前端不自行指定可信 `user_id`。Cookie 至少具备 `HttpOnly` 与 `SameSite` 属性；生产 HTTPS 环境启用 `Secure`。Cookie 在活动时续期一年。
- 数据库：采用 PostgreSQL；沿用项目规划的 SQLAlchemy 2.x 异步 ORM 与 Alembic。开发、测试和运行环境需要可配置的数据库连接。
- 多窗口行为：同源浏览器窗口共享 Cookie 和匿名用户；每个会话由独立 `conversation_id` 标识。后端会话列表按最近更新时间排序，未来前端可默认打开最近会话。
- 匿名身份依赖浏览器保存的 Cookie。用户清除 Cookie 或更换浏览器后，系统无法证明其与旧匿名用户是同一人；旧数据到期后清理。
- Cookie 在跨源部署时需要正确配置前端凭证发送与后端 CORS 凭证策略；同源部署和本地代理也必须保持请求与 Cookie 的来源一致。

## 验收标准

1. 首次访问会话 API 时，后端建立匿名用户身份并返回持久 Cookie；同一浏览器后续窗口和请求被识别为同一匿名用户。
2. 会话列表 API 只返回当前 Cookie 对应匿名用户的会话，并按最近更新时间排序；新用户返回空列表。
3. 后端支持创建会话、按 ID 读取有序历史和向会话发送消息；消息包含角色、内容、顺序和时间，助手回答保存 PDF 来源。
4. 向指定会话追问时，RAG 回答能够使用该会话先前保存的消息；后端重启后，会话列表与历史仍可读取。
5. 使用另一个匿名 Cookie 访问他人会话时，后端拒绝访问，且不会返回对方的会话内容。
6. 最近活动满一年的匿名用户及其关联会话、消息会被清理；活动中的访客会续期 Cookie 与最近活动时间。
7. PostgreSQL 表结构可通过迁移从空数据库创建；数据库连接通过环境配置提供，不在源码中硬编码凭证。

## 待确认问题

- GitNexus 代码索引未能刷新：前端仓库索引落后 8 个提交，刷新时 npx 缓存缺少 `is-fullwidth-code-point` 依赖；本次现状结论以直接读取的源码和项目文档为依据，GitNexus 调用图未验证。
- 本机没有发现 PostgreSQL 监听器或 `psql` 命令；真实 PostgreSQL 集成验证需要后续提供数据库环境。

# 匿名用户多会话与聊天历史持久化 技术方案与实施计划

- 需求标识：2026-12-20-anonymous-chat-history-design
- 节点：技术方案与实施计划（design-and-plan）
- 方案版本：第 3 次；目录按共享数据层与 PostgreSQL 后端分层，前端仓库任务按用户选择暂缓

## 目标与约束回顾

当前实施只改 `lm-agent` 后端：实现匿名身份、PostgreSQL 会话/消息持久化、会话 API 和 PDF Search RAG 历史读取；前端 UI 不在此任务范围。目标数据库为 PostgreSQL；同源窗口共享匿名身份；一年无活动后身份和关联历史过期并清理。

## 方案概述

采用 SQLAlchemy 2.x 异步 ORM、asyncpg 和 Alembic。当前只连接 PostgreSQL；共享模型和查询层尽量使用 SQLAlchemy 通用接口，PostgreSQL 专属类型与配置放在后端目录。未来增加 MySQL 等关系型数据库时，再增加对应驱动和后端适配，不在本次实现其他数据库。

数据库目录按共享职责与数据库后端分层：

```text
src/db/
├── __init__.py
├── base.py                 # ORM 基类和共享 metadata
├── types.py                # 模型使用的通用类型入口
├── session.py              # 从数据库 URL 创建 Engine、Session 和请求依赖
├── models/
│   ├── __init__.py
│   ├── user.py
│   ├── conversation.py
│   └── message.py
├── repositories/
│   ├── __init__.py
│   ├── users.py
│   ├── conversations.py
│   └── messages.py
└── backends/
    ├── __init__.py
    └── postgresql/
        ├── __init__.py
        └── types.py        # PostgreSQL 专属类型，例如 JSONB

migrations/                 # 项目根目录的 Alembic 环境；当前迁移按 PostgreSQL 验证
```

`models/` 和 `repositories/` 不包含 Cookie、HTTP 或 PostgreSQL 连接细节。`db/types.py` 为模型提供统一类型名，并按当前数据库方言选用实现；例如 PostgreSQL 使用 JSONB，其他 SQLAlchemy 方言可使用对应的 JSON 类型。`session.py` 根据配置的数据库 URL 选择驱动；本次只安装和验证 asyncpg。新增数据库时还需配置驱动、检查类型和查询兼容性，并验证或补充迁移脚本；目录结构本身不代表其他数据库已经可直接切换。

匿名用户、会话和消息仍是三张共享表，以外键表达归属关系。`users` 存储匿名用户 UUID 和凭证 SHA-256 哈希；浏览器仅持有后端签发的高熵随机凭证 Cookie。Cookie 设置 `HttpOnly`、`SameSite=Lax`；HTTPS 环境设置 `Secure`；每次活动续期一年。后端按 Cookie 哈希识别用户，不接受前端直接指定可信用户 ID。

PDF Search 的数据库读写使用异步 Session；当前 RAG 链为同步调用，放入工作线程执行，避免阻塞 FastAPI 事件循环。每次调用先按用户校验会话归属并读取按顺序排列的历史，再调用现有检索问答链；成功后在一个短事务中保存用户问题、助手回答、来源，并更新会话标题与更新时间。数据库事务不跨越模型生成等待时间。

每天由应用 lifespan 启动的清理循环删除最近活动时间早于一年的匿名用户；用户外键级联删除会话和消息。删除条件按数据库时间判断，操作可重复执行。数据库连接通过环境变量配置；Cookie 跨源使用时需显式配置允许的前端来源和凭证策略。

## 改动清单

| 位置 | 改动内容 | 原因 |
| --- | --- | --- |
| `pyproject.toml`、`uv.lock` | 增加 SQLAlchemy asyncio、asyncpg、Alembic 依赖；把 `db` 包及子包加入 setuptools 包发现 | 提供当前 PostgreSQL 异步访问与版本化迁移 |
| `src/db/`、`alembic.ini`、`migrations/` | 增加共享 Base、类型入口、Session 工厂、分表模型和 repositories；PostgreSQL 专属类型放入 `backends/postgresql/` | 将业务数据访问与数据库方言细节分开，为后续关系型数据库留出扩展点 |
| `src/core/config.py`、`src/core/auth.py`、`src/core/cleanup.py`、`src/api/deps.py`、`src/main.py` | 配置数据库 URL；应用层处理匿名 Cookie 和清理循环；main lifespan 管理后台任务 | 将身份流程、数据访问和应用生命周期分开 |
| `src/api/v1/routes/demo/pdf_search/router.py`、`schemas.py` | 增加会话列表/创建/读取历史接口；聊天接口检查会话归属并处理匿名 Cookie | 支持后端会话管理并阻止跨访客读取 |
| `src/demos/pdf_search/service.py`、`src/memory/` | 从持久化历史构造 RAG 上下文，生成后保存消息和来源；PDF Search 不再依赖内存会话存储 | 让历史可跨请求、进程和重启恢复 |
| `tests/` | 增加匿名身份、会话归属、会话列表、历史持久化和清理测试 | 覆盖核心验收行为 |

前端仓库 `lm-project/front/qiankun` 暂不改动，也不在该仓库初始化 `.spec`。后端 API 契约为未来前端会话列表和历史切换提供基础。

## 接口与数据

- `GET /api/v1/demo/pdf-search/conversations`：建立或识别匿名访客身份，返回其会话列表，按 `updated_at` 倒序；无会话时返回空列表。
- `POST /api/v1/demo/pdf-search/conversations`：创建空会话并返回会话 ID。标题初始为“新会话”，首次提问后更新为首条问题的截断文本。
- `GET /api/v1/demo/pdf-search/conversations/{conversation_id}/messages`：校验归属后按消息顺序返回历史及助手来源。
- `POST /api/v1/demo/pdf-search/chat`：保留现有路径；请求含 `message` 和 `conversation_id`。为兼容首次调用，缺少会话 ID 时创建新会话；指定其他访客会话时返回 404。
- `users`：`id UUID PK`、唯一 `anonymous_token_hash`、`created_at`、`last_seen_at`。
- `conversations`：`id UUID PK`、`user_id FK`、`title`、`created_at`、`updated_at`；索引 `(user_id, updated_at)`。
- `messages`：`id UUID PK`、`conversation_id FK`、`role`、`content TEXT`、`sources JSON`（助手消息；PostgreSQL 方言使用 JSONB）、`sequence`、`created_at`；索引及唯一约束 `(conversation_id, sequence)`。
- 请求来自不同源时，前端请求需带 Cookie 凭证；后端 CORS 不可使用通配来源配合凭证。

## 备选与取舍

- 同步 SQLAlchemy：改动少，直接匹配当前同步 RAG 调用；未选，因为项目路线文档规定 SQLAlchemy 用于异步数据访问。
- 异步 SQLAlchemy + asyncpg：选用，符合项目路线；RAG 的同步调用通过工作线程隔离，数据库访问保持异步。
- 前端自行生成匿名 UUID：未选，前端可改写该值，不适合作为访客身份凭证；后端 Cookie 由浏览器自动随同源请求发送。

## 风险与回退

- 清除或丢失 Cookie 后匿名访客无法找回原会话；数据库保留到最近活动满一年后清理。没有账号恢复能力属于产品限制。
- PostgreSQL 不可用时会话列表、读取和聊天持久化不可用；启动/健康检查需明确报告数据库连接失败。
- 多个应用进程可能同时运行清理循环；清理按同一截止时间执行且可重复，删除语句需保证幂等。
- 迁移采用新增表和约束；回退应用版本时保留迁移数据，不执行会丢失用户消息的自动 downgrade。
- 当前 GitNexus 索引无法刷新，方案按源码和项目文档制定；实现前仍需以代码审查和测试验证调用关系。

## 任务拆分

| 任务 | 范围与产出 | 依赖 | 可并行 | 执行者 |
| --- | --- | --- | --- | --- |
| 后端匿名身份、数据库与 PDF 会话 API | PostgreSQL 模型/迁移、Cookie 识别、会话 API、RAG 历史读写和过期清理 | 无 | 否 | 后端实现者 |
| 后端持久化验收测试 | 匿名 Cookie、会话归属、历史读写、迁移和过期清理测试 | 后端实现完成 | 否 | 后端测试者 |

两个任务都只修改 `lm-agent` Git 仓库。前端仓库任务暂缓，未来需在其自身项目配置中另行规划。测试任务依赖后端实现完成；完整 PostgreSQL 集成验收由后续 verification 节点执行。

## 并行批次与禁止并行项

- 无并行任务；后端实现完成后再编写和运行验收测试。
- 不允许多个任务同时改 Alembic 模型或迁移。

## 合流检查与验证方式

- 在专用 PostgreSQL 测试库运行 Alembic upgrade；运行 `uv run pytest`；确认匿名用户隔离、会话查询权限、消息顺序和过期清理。
- 未提供可用 PostgreSQL 测试连接时，数据库集成验收标记未验证，不以 SQLite 或 mock 结果代替 PostgreSQL 结论。

## 执行顺序与里程碑

1. 方案确认后实现数据库、Cookie、会话 API 和 RAG 持久化。
2. 顺序补齐后端验收测试；在 PostgreSQL 测试库执行迁移和集成验收。
3. 审查通过后同步后端项目指南，记录匿名 Cookie 的恢复限制和一年留存策略；前端 UI 留待其仓库的独立设计。

## 风险与依赖

- 需要提供 PostgreSQL 开发/测试数据库及 `DATABASE_URL`；目前本机没有发现 PostgreSQL 监听器或 `psql` 命令。
- 前端与后端在生产环境的来源关系尚未确认；若跨源部署，需要明确允许的源并设置凭证 CORS。
- GitNexus CLI 刷新因 npx 缓存缺少 `is-fullwidth-code-point` 失败，相关调用图未验证。
