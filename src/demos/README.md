# Demos

本目录存放可独立运行的示例程序及其专属业务服务。PDF Search 的 HTTP 路由和 schema 位于 `src/api/v1/routes/demo/pdf_search/`，可复用问答服务位于本目录的 `pdf_search/service.py`，命令行示例复用该服务。

## PDF Search

在项目根目录运行命令行示例：

```powershell
uv run --project . python -m demos.pdf_search.demo
```

运行前需安装 `pdf-search` extra，并配置可用的模型和嵌入服务。服务实例和会话历史保存在当前进程内；进程重启后会清空，多 worker 之间也不共享。
