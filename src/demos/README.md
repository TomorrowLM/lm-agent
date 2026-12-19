# Demos

本目录存放可独立运行的示例程序，不存放 FastAPI 路由。HTTP 接口统一放在 `src/api/v1/routes/`，接口请求与响应模型放在 `src/api/v1/schemas/`。

## PDF Search

`pdf_search/demo.py` 演示如何加载 `src/assets/chatgpt.pdf`、建立 FAISS 索引，并创建带会话历史的 RAG 问答链。

在项目根目录运行：

```powershell
uv run --project . python -m demos.pdf_search.demo
```

运行前需安装 `pdf-search` extra，并配置可用的模型和嵌入服务。示例使用进程内会话历史，进程结束后历史会清空。
