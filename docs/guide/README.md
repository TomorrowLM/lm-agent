# 项目指南

> 本文是 lm-agent 目录结构和 API 能力的入口；能力实现与请求流程见对应说明。

## 项目概览

- 项目用途：基于 FastAPI 提供 Agent 聊天 API，并为 Provider、知识库、记忆和 Demo 场景提供清晰的模块边界。
- 主要使用者：集成 API 的前端/HTTP 客户端，以及扩展 Agent 和 Demo 能力的开发者。
- 核心目标：保留现有聊天与 SSE 协议，同时让后续知识库、记忆和 Demo 能力沿模块边界扩展。

## 能力关系图

```mermaid
flowchart LR
    Client[前端或 HTTP 调用方] --> API[版本化 API]
    API --> Agent[Agent 聊天服务]
    Agent --> Model[DeepSeek 兼容 API]
    API --> Demo[Demo 路由入口]
    Agent -.后续扩展.-> Knowledge[Knowledge]
    Agent -.后续扩展.-> Memory[Memory]
    Provider[Provider 适配器] -.可单独使用.-> Model
```

## 能力地图

### 对话 API 与模块化后端

- **解决的问题：** 为聊天与 Demo API 提供统一入口，并按领域组织后端模块。
- **主要场景：** 同步聊天、SSE 流式聊天、后续接入 Demo 子路由。
- **代码入口：** `src/main.py`、`src/api/v1/router.py`
- **相关设计：** [lm-agent 目录结构调整](../design/2026-12-17-directory-restructure-design/index.md)
- **详细说明：** [对话 API 与模块化后端](capabilities/agent-api.md)

## 跨能力场景

| 场景 | 涉及能力 | 说明 |
|---|---|---|
| 聊天请求与 SSE 流 | 对话 API 与模块化后端 | [查看场景](scenarios/chat-request-flow.md) |

## 业务术语

- 共享技术术语见[术语表](glossary.md)。
