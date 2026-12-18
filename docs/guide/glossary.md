# 业务术语表

> 记录多个能力共用、容易产生歧义的技术术语；定义与当前代码行为一致。

| 术语或状态 | 统一定义 | 适用范围 | 依据或关联文档 |
|---|---|---|---|
| `src` 布局 | Python 应用包位于 `src/` 下，通过项目安装配置暴露为可导入包；应用导入使用 `api.*`、`agent.*`、`core.*` 等顶层领域包 | 全项目 | [对话 API 与模块化后端](capabilities/agent-api.md)、`pyproject.toml` |
| API v1 router | 汇总版本化 HTTP 路由并统一挂载到 `/api/v1` 的 FastAPI router | HTTP API | `src/api/v1/router.py` |
| Agent | 接收 API 业务请求并组织模型调用的应用服务；当前聊天服务为 `AgentService` | Agent API | `src/agent/service.py` |
| Provider | 对模型供应商或 SDK 的适配模块；Provider 不等同于当前聊天业务流程 | Agent API | `src/providers/` |
| SSE | Server-Sent Events 的缩写；服务器通过一个 HTTP 流按事件发送文本更新 | 流式聊天 API | `src/agent/streaming.py` |
| Demo router | Demo 场景端点的 FastAPI 路由集合；经 Demo 聚合器挂到 `/api/v1/demos` | Demo API | `src/demos/router.py` |
| Embedding fallback | GLM Embedding 不可用时使用 Hugging Face 模型的可选回退；回退依赖由 `embeddings-fallback` extra 安装 | Provider | `src/providers/embeddings.py`、`pyproject.toml` |
