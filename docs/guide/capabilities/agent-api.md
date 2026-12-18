# 对话 API 与模块化后端

## 职责与边界

本能力通过 FastAPI 提供健康检查、同步聊天和 SSE 流式聊天接口，并将应用装配、Agent 服务、Provider 适配和 Demo 路由分到清楚的 Python 包中。前端或其他 HTTP 客户端通过版本化 API 发起请求。

当前聊天服务直接使用 OpenAI 兼容的 AsyncOpenAI 客户端访问 DeepSeek。`providers/` 下的多模型工厂和 Embedding 适配器可单独使用，尚未接入 `AgentService` 的聊天调用路径。`knowledge/` 与 `memory/` 目前只有扩展包，不包含 RAG 或持久化实现。PDF Search 仅有空路由骨架，不实现上传、索引或问答业务。

## 参与角色与核心对象

- 角色：调用方（例如前端）、FastAPI 应用、Agent 服务、外部模型 API、后续编写 Demo 的开发者。
- 核心对象：`ChatRequest` 携带消息和模型参数；`AgentService` 调用模型；SSE 流使用稳定事件类型和 ID 字段传递增量响应。
- 相关能力：Provider 适配；后续可接入 Knowledge Retrieval 和 Memory。

## 代码入口

| 位置 | 职责 | 说明 |
|---|---|---|
| `src/main.py` | 应用创建与资源生命周期 | `create_app()` 注册 API router；lifespan 创建并关闭 `AgentService` |
| `src/api/v1/router.py` | API v1 汇总 | 挂载聊天、健康检查和 Demo 路由 |
| `src/api/v1/routes/chat.py` | 聊天 HTTP 入口 | 提供同步聊天与 SSE 流式聊天 |
| `src/agent/service.py` | 当前聊天服务 | 通过 `AsyncOpenAI` 发送请求 |
| `src/agent/streaming.py` | SSE 事件编排 | 生成开始、增量、完成及失败事件 |
| `src/core/config.py` | 配置 | 从项目根 `.env` 和环境变量读取设置 |
| `src/providers/` | Provider 适配器 | 包含多模型聊天工厂和 GLM Embedding |
| `src/demos/router.py` | Demo 路由汇总 | 从 `/api/v1/demos` 接入场景 router |

## 主要场景

### 聊天请求

- **目的：** 调用方通过同步或流式 HTTP 接口获得模型回复。
- **触发与前置条件：** 应用已启动，调用方提交含 `message` 的 JSON 请求。

| 步骤 | 参与者与操作 | 系统响应 | 数据或状态变化 | 可观察结果 | 对应代码 |
|---|---|---|---|---|---|
| 1 | 调用方请求 `/api/v1/chat` 或 `/api/v1/chat/stream` | FastAPI 按 API v1 路由分发 | 无 | 同步 JSON 或 `text/event-stream` | `api/v1/routes/chat.py` |
| 2 | 路由通过依赖获取 Agent 服务 | `get_agent_service` 从 `app.state` 读取 lifespan 管理的实例 | 无 | 服务执行聊天调用 | `core/dependencies.py`、`main.py` |
| 3 | Agent 服务调用 DeepSeek 兼容 API | 同步接口返回完整回复；流式接口逐段返回文本 | 流式场景递增事件序号 | JSON 回复或多个 SSE 事件 | `agent/service.py`、`agent/streaming.py` |

#### 规则与分支

- API 前缀为 `/api/v1`；同步聊天路径为 `/chat`，流式路径为 `/chat/stream`，健康检查路径为 `/health`。
- 流式事件按 `STREAM_CREATED`、`MESSAGE_STARTED`、零个或多个 `ANSWER_DELTA`、`MESSAGE_COMPLETE`、`STREAM_COMPLETED` 顺序发送。模型调用失败时以 `STREAM_FAILED` 结束，错误响应不包含底层异常或密钥。
- `GLMEmbeddings` 仅在显式使用时工作。GLM 不可用时会尝试 Hugging Face 回退；安装该可选依赖组使用 `uv sync --extra embeddings-fallback`。不同 Embedding 模型的向量不能混用。
- `.env` 位于项目根目录。Provider 配置由 `core/config.py` 统一读取。

#### 异常路径

- 聊天流模型调用失败：返回稳定的 `CHAT_STREAM_FAILED` 错误码和可重试提示。
- Embedding 回退但未安装可选 extra：抛出说明安装命令的 `RuntimeError`。

#### 验证位置

- 测试：`tests/integration/test_chat_stream.py`（本次未运行）。
- 相关流程：[聊天请求与 SSE 流](../scenarios/chat-request-flow.md)。

### Demo 路由扩展

- **目的：** 让后续 Demo 路由通过统一 API 前缀供调用方使用。
- **触发与前置条件：** 开发者在对应 Demo 场景 router 中增加实际端点，并由聚合器纳入。

| 步骤 | 参与者与操作 | 系统响应 | 数据或状态变化 | 可观察结果 | 对应代码 |
|---|---|---|---|---|---|
| 1 | 开发者在 `demos/pdf_search/router.py` 添加路由 | `demos/router.py` 汇总场景 router | 当前无 Demo 业务数据 | 新端点使用 `/api/v1/demos/pdf-search/...` 前缀 | `demos/pdf_search/router.py`、`demos/router.py` |
| 2 | v1 router 挂载 Demo 聚合器 | FastAPI 注册场景端点 | 无 | 调用方通过 API v1 访问 | `api/v1/router.py` |

#### 规则与分支

- 目前 `/api/v1/demos` 下没有实际业务端点；只有子路由接入点。
- PDF 上传、切分、Embedding、向量存储和检索回答由后续 Demo 实现负责。

#### 异常路径

- 无；当前空 router 不处理 HTTP 请求。

## 相关资料

- [聊天请求与 SSE 流](../scenarios/chat-request-flow.md)
- [目录结构设计与验收范围](../../design/2026-12-17-directory-restructure-design/index.md)
