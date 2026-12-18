# PDF Search Demo

该目录用于编写 PDF 检索 Demo API。路由聚合器已将此子路由挂载到 `/api/v1/demos/pdf-search`；目前没有实现任何端点或业务逻辑。

建议在本目录内添加该 Demo 专属的请求/响应模型与场景服务，并在 `router.py` 声明 FastAPI 路由。共享能力应复用 `knowledge/`、`providers/` 和 `memory/` 中的正式模块。
