# lm-agent 目录结构调整

- 需求标识：2026-12-17-directory-restructure-design
- 流程：standard
- 当前阶段：已交付
- 日期：2026-12-17

## 背景与目标

当前应用采用根目录下的 `api/`、`core/`、`models/`、`services/` 分层；Agent、RAG 和记忆能力增加后，通用层会混合业务流程与外部模型适配。目标是以 `src/` 为源代码根目录，直接放置 `api/`、`core/`、`agent/`、`knowledge/`、`memory/`、`providers/` 和 `demos/` 领域包，为前端 `D:\LM\lm-project\front\qiankun\packages\ai` 预留可挂载的 Demo API；具体 Demo 业务由用户后续编写。

## 方案修订记录

- 初始方案采用 `src/lm_agent/` 作为统一 Python 包目录，并已获用户确认。
- 用户随后明确不需要 `D:\LM\lm-agent\src\lm_agent` 这一层，并确认采用 `src/main.py` 与 `src/` 下直接领域包的布局。此修订覆盖初始方案中的包根路径、导入名和启动入口；模块职责、API 契约及 Demo 边界保持原批准内容。

## 现状

- FastAPI 应用工厂和 lifespan 原位于根 `main.py`；聊天路由位于 `api/routes/chat.py`，业务模块位于 `services/`。
- `services/agent.py` 直接使用 `AsyncOpenAI`；旧 `core/agent/llm.py`、`embedding.py` 尚未接入聊天服务调用路径。
- 配置入口原位于 `core/config.py`，负责 `.env` 加载和 Pydantic Settings；Provider 代码曾通过 `os.getenv()` 读取模型凭据。
- 聊天 SSE 事件编排原位于 `services/chat_stream.py`；事件模型在 `models/events.py`，ID 生成在 `core/agent/ids.py`。
- `pyproject.toml` 使用 setuptools；原包发现规则指向项目根目录包。
- GitNexus 无法为本仓库建立索引：CLI 缺少临时依赖 `is-fullwidth-code-point`，MCP 仓库清单中也未登记 `lm-agent`；调用图影响范围未验证。

## 范围

- 本次包含：
  - 将应用模块迁入 `src/`；领域包直接位于 `src/` 下，不创建 `src/lm_agent/`。
  - 将 API 路由版本化到 `src/api/v1/routes/`，保留现有聊天与健康端点路径。
  - 将 Agent 编排与聊天协议整理到 `src/agent/`；将 SDK 适配放入 `src/providers/`；为知识库与记忆建立明确目录边界。
  - 配置位于 `src/core/config.py`，从项目根 `.env` 加载；Provider 通过统一 Settings 读取模型变量；`core/__init__.py` 不导入 Agent 或 Provider 实现。
  - 创建 Demo 聚合路由和 PDF Search 空路由骨架，供用户后续编写并挂载到 `/api/v1/demos/...`。
  - 迁移现有 SSE 测试到 `tests/integration/` 并更新导入；更新 README、setuptools 包发现和开发启动命令。
  - 将 Hugging Face Embedding 回退依赖作为可选 extra 声明，并说明启用方式。
  - 保留现有工作区未提交内容，包括 `docs/front.md`、`docs/steps.md`、`core/proxy.py`、配置和应用工厂改动。
- 本次不做：
  - 不实现 PDF 上传、切分、Embedding、向量存储或问答业务。
  - 不新增 RAG 或记忆的具体外部服务、数据库或供应商实现。
  - 不修改前端项目或其 API 消费代码；现有聊天 API 契约保持不变。
  - 不清理或覆盖已有未提交文件和用户文档。

## 约束与依赖

- 保持 FastAPI、Pydantic Settings、uv、OpenAI SDK 和现有 SSE 协议。
- Python 模块使用 `api.*`、`agent.*`、`core.*`、`providers.*` 等领域顶层导入；发行包仍名为 `lm-agent`，但不额外套 `lm_agent` Python 包。
- `src/main.py` 作为 `main` 顶层模块打包，开发启动使用 `uvicorn main:app`。
- Demo 由自身路由聚合器纳入 API；业务 Demo 文件由用户后续实现。
- `.env` 位于项目根目录，环境变量优先于 dotenv 值。
- 以源码导入搜索、目录清单和 `git diff --check` 交叉核对；GitNexus 调用图未验证。

## 验收标准

- 应用代码位于 `src/`；`main.py`、`api/`、`core/`、`agent/`、`knowledge/`、`memory/`、`providers/` 和 `demos/` 是直接子项，没有 `src/lm_agent/`。
- setuptools 从 `src` 发现领域包，并将 `main` 暴露为顶层模块；启动命令为 `uvicorn main:app`。
- 领域导入使用 `api.*`、`agent.*`、`core.*` 等顶层路径，不残留 `lm_agent.*` 导入。
- 原有 `/api/v1/chat`、`/api/v1/chat/stream`、`/api/v1/health` 路由及 SSE 事件协议保持不变。
- `/api/v1/demos` 路由聚合可接入场景子路由；不包含虚构的 Demo 业务端点。
- `core/__init__.py` 不导入 Agent/Provider 实现；Agent 和 Provider 公共符号由其领域包导出。
- 现有测试源文件迁移并更新导入；所有用户已有未提交代码与文档内容保留。
- 差异无空白错误；不运行测试，实际执行的其他检查及未验证范围如实记录。

## 待确认问题

无。目录层级已由用户明确选择并确认。

## 技术方案

采用 Python `src` 布局，但不设统一应用包。`src/` 下的领域包就是可导入包，发行项目继续使用元数据名 `lm-agent`。HTTP API 保持版本化路由；Agent 业务、知识库、记忆和 Provider 分别按领域拆分；`core/` 只承载配置、依赖装配、错误设施和通用工具。根 `src/main.py` 负责创建 FastAPI 应用与注册路由。

```text
lm-agent/
├── pyproject.toml
├── uv.lock
├── docs/
├── tests/
│   ├── unit/
│   └── integration/
└── src/
    ├── main.py
    ├── api/
    │   └── v1/
    │       ├── router.py
    │       ├── routes/
    │       │   ├── chat.py
    │       │   └── health.py
    │       └── schemas/
    │           └── chat.py
    ├── core/
    │   ├── config.py
    │   ├── dependencies.py
    │   ├── proxy.py
    │   └── sse.py
    ├── agent/
    │   ├── service.py
    │   ├── streaming.py
    │   ├── tools/
    │   └── protocol/
    │       ├── events.py
    │       └── ids.py
    ├── knowledge/
    ├── memory/
    │   └── providers/
    ├── providers/
    │   ├── chat_models.py
    │   └── embeddings.py
    └── demos/
        ├── router.py
        └── pdf_search/
            ├── router.py
            └── README.md
```

### 文件映射与数据流

- 根 `main.py` 移入 `src/main.py`；通过 `api.v1.router` 注册 API，并使用 `uvicorn main:app` 启动。
- `api/routes/chat.py`、`health.py` 移入 `src/api/v1/routes/`；聊天请求模型移入 `src/api/v1/schemas/chat.py`。
- `services/agent.py` 移入 `src/agent/service.py`；`services/chat_stream.py` 移入 `src/agent/streaming.py`；依赖解析移入 `src/core/dependencies.py`。
- 旧 `core/agent/llm.py`、`embedding.py` 移入 `src/providers/chat_models.py`、`embeddings.py`；ID 和事件分别位于 `src/agent/protocol/ids.py`、`events.py`。
- `core/config.py`、`core/sse.py` 与 `core/proxy.py` 迁入 `src/core/`；配置通过 `Path(__file__).resolve().parents[2] / ".env"` 定位仓库根目录。
- `/api/v1/demos` 由 `demos/router.py` 汇总各场景，再由 `api/v1/router.py` 挂载。PDF Search 仅创建空 APIRouter 和 README，不实现端点或业务。
- 请求流：HTTP route → Agent service → OpenAI 兼容 API。Provider 的多模型工厂与当前 `AgentService` 调用路径分离；Knowledge 与 Memory 暂只提供领域扩展点。

### 打包配置

- setuptools `package-dir` 将包根映射到 `src`，`py-modules` 包含 `main`。
- 包发现包含 `api*`、`agent*`、`core*`、`knowledge*`、`memory*`、`providers*` 和 `demos*`。
- 本地启动入口为 `uv run uvicorn main:app --reload`。

### 备选与取舍

- 根目录直接放全部代码：导入简单，但项目运行时文件和 Python 包混在一起。
- 使用 `src/lm_agent` 统一包：命名空间更稳，但用户明确不希望增加该目录层级。
- 选择 `src/` 下直接领域包：保留源代码与项目配置的分隔，并按用户指定去掉统一包目录；需要在 setuptools 中显式发现各顶层领域包和 `main` 模块。

### 风险与回退

- `src` 直接包布局涉及顶层模块发现；需核对 `package-dir`、`py-modules` 和 `packages.find` 配置一致。
- 顶层领域包名在 Python 环境中可能与其他同名包冲突；当前项目通过 uv 项目环境运行，不扩展额外命名空间。
- `.env` 路径从 `src/core/config.py` 需使用 `parents[2]` 定位仓库根目录；不得输出或修改密钥值。
- GitNexus 无索引可用；以全仓导入搜索、目录检查和 `git diff --check` 交叉核对。
- 回退方式为按映射恢复旧目录与导入，不覆盖当前用户改动；不删除既有文档。

### 任务拆分

| 任务 | 范围与产出 | 依赖 | 可并行 | 执行者 |
|---|---|---|---|---|
| 将 lm-agent 迁移为 src 直系领域包 | 移动应用模块和测试、建立领域与 Demo 路由骨架、更新导入/打包/文档；验证目录和静态引用 | 无 | 否，共享迁移路径和导入关系 | 当前会话 |

### 执行顺序与验证方式

1. 将现有 `src/lm_agent` 的领域目录移为 `src/` 直接子包，将应用入口移为 `src/main.py`。
2. 改为 `api.*`、`agent.*`、`core.*`、`providers.*` 等顶层领域导入；修正 `.env` 根路径。
3. 更新 setuptools `package-dir`、`py-modules` 和包发现规则；启动命令改为 `uvicorn main:app`。
4. 更新 Demo 路由、现有测试导入、README 和项目指南，保留原 API/SSE 契约。
5. 搜索 `lm_agent` 残留、核对目录与差异；运行 `uv lock --check` 和 `git diff --check`。本次不运行测试。

## 交付记录

- 交付日期：2026-12-18。
- 应用入口在 `src/main.py`；API、Agent、Core、Knowledge、Memory、Provider 和 Demo 包直接位于 `src/`，未保留 `src/lm_agent/` 包层。
- 现有聊天、SSE 和健康路由保持；Demo/PDF Search 仍为空路由骨架。Hugging Face Embedding 回退以 `embeddings-fallback` 可选 extra 提供。
- 指南已写入 `docs/guide/`，根 README 链接到指南索引与本设计记录。
- 验证：`uv lock --check` 通过；`uv build` 的 sdist 和 wheel 构建成功，wheel 包含 `main.py` 与直接领域包；导入搜索无 `lm_agent`、旧 `models` 或旧 `services` 引用；`git diff --check` 退出码 0。
- 独立审查：最终 `src/` 直系包布局为 PASS，无未解决 Critical/Important。审查提及的 README 指南索引链接已通过创建 `docs/guide/README.md` 解决。
- 未运行 pytest、导入烟测或 API 服务；GitNexus 索引和影响分析不可用，均未作为通过依据。
- `docs/steps.md` 保留原有规划内容，未按新布局改写；PDF Search、RAG 与 Memory 业务留待后续实现。
