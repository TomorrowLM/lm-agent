# lm-agent

AI Agent 后端服务，基于 FastAPI + OpenAI SDK 构建，支持多模型对话、流式响应，预留 LangChain/CrewAI 等 Agent 框架扩展接口。

## 环境

- Python >= 3.10（uv 管理）
- 依赖见 `pyproject.toml`

### uv 工作流

```mermaid
graph LR
    A[pyproject.toml] -->|声明依赖| B[uv]
    B -->|下载 Python 3.10| C[~/.local/share/uv/python/]
    B -->|创建虚拟环境| D[.venv/]
    D -->|符号链接| C
    E[.vscode/settings.json] -->|指定解释器| D
    F[uv run] -->|自动激活| D
```

| 层 | 说明 |
|----|------|
| `uv` | Python 包管理器（替代 pip + venv），负责下载 Python 本体 + 创建 `.venv` + 安装依赖 |
| `pyproject.toml` | 声明项目依赖与包发现规则，`uv sync` 安装 `main` 应用入口、领域包及其依赖 |
| `.python-version` | 声明项目需要 Python 3.10，uv 自动识别 |
| `.venv/bin/python` | 符号链接 → uv 管理的 CPython 3.10 |
| `uv.lock` | 锁定精确依赖版本 |
| `.vscode/settings.json` | 告诉 VS Code 使用 `.venv/bin/python` 运行/调试代码 |

## 项目架构

```mermaid
graph LR
    A[src/main.py] --> B[api/v1/router.py]
    B --> C[API routes]
    B --> D[Demo routes]
    C --> E[agent]
    E --> F[providers]
    E -.后续能力.-> G[knowledge / memory]
    F --> H[外部模型 API]
    I[core/config.py] -->|统一配置| E
    I -->|统一配置| F
```

- `src/main.py`：`create_app()` 组装应用；lifespan 管理服务生命周期。
- `api/v1/`：版本化 HTTP 路由聚合与请求/响应模型。
- `agent/`：聊天业务、工作流和聊天事件协议。
- `providers/`：LLM 与 Embedding 的外部 SDK 适配；密钥由 `core/config.py` 集中提供。
- `knowledge/`、`memory/`：为后续知识检索与会话记忆预留领域包。
- `demos/`：保存可通过 `/api/v1/demos/...` 接入的示例 API；PDF Search 目前只有路由骨架，没有业务端点。
- `core/`：配置、依赖装配和通用工具，不负责导出 Agent/Provider 实现。

当前 CORS 仍允许所有来源，适合本地开发；部署到生产环境时应改为明确的前端来源列表。

更多能力边界和代码入口见[项目指南](docs/guide/README.md)，目录方案与验收依据见[本次设计记录](docs/design/2026-12-17-directory-restructure-design/index.md)。

## 快速开始

```bash
uv sync
uv run uvicorn main:app --reload
```

访问 `http://127.0.0.1:3000/docs` 查看 Swagger 自动文档。

服务监听地址与端口由 `.env` 中的 `HOST` / `PORT` 控制，默认 `127.0.0.1:3000`。

## 目录

| 文件/目录 | 作用 |
|-----------|------|
| `src/main.py` | FastAPI 应用工厂、lifespan 与开发入口 |
| `src/api/v1/` | 版本化 HTTP 路由和 API schemas |
| `src/agent/` | Agent 服务、流式编排和聊天协议 |
| `src/knowledge/` | 知识库导入与检索扩展点 |
| `src/memory/` | 会话记忆扩展点 |
| `src/providers/` | 聊天模型与 Embedding SDK 适配器 |
| `src/demos/` | 可挂载到 API 的示例场景路由 |
| `src/core/` | 集中配置、依赖和通用工具 |
| `pyproject.toml` | 项目元数据与依赖声明 |
| `.env` | 环境变量（API Key 等） |
| `.vscode/` | VS Code 配置（解释器路径） |
| `.venv/` | uv 管理的虚拟环境 |

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/v1/health` | 健康检查 → `{"status":"ok"}` |
| `POST` | `/api/v1/chat` | 非流式对话，请求体 `{"message":"...","model":"deepseek-chat"}` |
| `POST` | `/api/v1/chat/stream` | SSE 流式对话 |
| `GET` | `/docs` | Swagger 自动文档 |

## 环境变量

在 `.env` 中设置：

- `HOST` / `PORT` — 服务监听地址与端口（默认 `127.0.0.1:3000`）
- `OPENAI_BASE_URL` / `OPENAI_API_KEY` — OpenAI 兼容接口
- `DEEPSEEK_BASE_URL` / `DEEPSEEK_API_KEY` — DeepSeek 接口
- `GLM_BASE_URL` / `GLM_API_KEY` — GLM 聊天与 Embedding Provider

如果要启用 GLM Embedding 不可用时的 Hugging Face 回退，额外安装可选依赖：

```bash
uv sync --extra embeddings-fallback
```

## Agent 扩展

`agent/service.py` 当前仍直接通过 `AsyncOpenAI` 调用 DeepSeek。多模型工厂和 GLM Embedding 适配位于 `providers/`，知识库与记忆目录目前仅提供后续扩展边界；具体 RAG、工具和记忆流程尚未实现。
