# 聊天请求与 SSE 流

## 场景目标

- **要达成的结果：** 调用方通过版本化 HTTP API 获得完整回复或逐段推送的聊天结果。
- **触发者与开始条件：** 前端或其他 HTTP 客户端向已启动的 FastAPI 应用提交 `ChatRequest`。
- **涉及能力：** [对话 API 与模块化后端](../capabilities/agent-api.md)。

## 端到端流程

| 步骤 | 参与者与操作 | 系统响应 | 数据或状态变化 | 可观察结果 | 对应能力与代码 |
|---|---|---|---|---|---|
| 1 | 调用方 `POST /api/v1/chat` 或 `/api/v1/chat/stream` | API v1 router 转发到 chat router | 无 | 根据路径进入同步或流式处理 | 对话 API：`src/api/v1/router.py`、`src/api/v1/routes/chat.py` |
| 2 | 路由获取 `AgentService` 依赖 | 依赖函数读取 `app.state.agent_service` | 服务实例由应用 lifespan 管理 | Agent 服务接收消息与模型名 | 对话 API：`src/core/dependencies.py`、`src/main.py` |
| 3 | `AgentService` 调用模型 | 同步模式等待完整结果；流式模式逐段产出文本 | 无会话历史持久化 | JSON 回复或文本增量 | 对话 API：`src/agent/service.py` |
| 4 | 流式路由序列化事件 | `stream_chat_events` 添加协议 ID 和序号 | 每个事件的 `seq` 递增 | SSE 客户端收到事件流 | 对话 API：`src/agent/streaming.py`、`src/agent/protocol/` |

```mermaid
sequenceDiagram
    actor Client as 调用方
    participant API as FastAPI API v1
    participant Agent as AgentService
    participant Model as DeepSeek 兼容 API
    Client->>API: POST /api/v1/chat[/stream]
    API->>Agent: chat 或 chat_stream(message, model)
    Agent->>Model: 模型请求
    Model-->>Agent: 完整响应或文本增量
    Agent-->>API: 回复内容
    API-->>Client: JSON 或 SSE 事件
```

## 业务规则与异常路径

- `/api/v1/chat` 返回同步 JSON；`/api/v1/chat/stream` 使用 SSE。
- 流式正常事件顺序：`STREAM_CREATED` → `MESSAGE_STARTED` → `ANSWER_DELTA`（可重复）→ `MESSAGE_COMPLETE` → `STREAM_COMPLETED`。
- 模型流失败时，最后发送 `STREAM_FAILED` 和稳定错误码 `CHAT_STREAM_FAILED`，不把底层异常内容暴露给调用方。
- 该聊天路径目前由 `AgentService` 直接调用 DeepSeek 兼容 API；`providers/chat_models.py` 的多模型降级工厂尚未接入此路径。
- 当前没有会话消息持久化，传入的会话 ID 只用于协议关联。

## 验证与相关资料

- 测试：`tests/integration/test_chat_stream.py`（本次未运行）。
- 代码说明：[对话 API 与模块化后端](../capabilities/agent-api.md)。
