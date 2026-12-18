# 节点证据：验证与验收

- 需求标识：2026-12-17-directory-restructure-design
- 节点：verification
- 记录时间：2026-12-18

## 执行内容

按用户最新确认调整为 `src/` 直接领域包后，检查源文件层级、导入路径、打包配置、应用入口、API/Demo 路由聚合、统一 Settings 和 Embedding 可选依赖；重新检查锁文件和差异格式，并构建发行包以核对其模块内容。

## 判定依据

| 验收项 | 结果 | 证据 |
| --- | --- | --- |
| `src/` 下直接包含应用入口和领域包，无 `src/lm_agent/` | 通过 | `glob src/*` 显示 `main.py`、`api/`、`agent/`、`core/`、`demos/`、`knowledge/`、`memory/`、`providers/`；`Test-Path src/lm_agent` 返回 `False` |
| setuptools 打包顶层 `main` 和直接领域包；入口使用 `main:app` | 通过 | `pyproject.toml` 映射 `package-dir` 到 `src`、声明 `py-modules = ["main"]`，并发现各直接包；`uv run uvicorn main:app --reload` 已写入 README；`uv build` 源分发包和 wheel 均成功，构建日志显示 `main.py` 及所有领域包进入 wheel |
| 依赖锁与项目配置一致 | 通过 | 最新 `uv lock --check` 退出码 0，输出 `Resolved 79 packages in 1ms` |
| 应用 Python 文件采用顶层领域导入，无旧统一命名空间 | 通过 | 对 `src/`、`tests/`、README 搜索 `lm_agent` 和 `src/lm_agent` 均无匹配；`models.*`、`services.*` 顶层导入搜索无匹配 |
| 原聊天、流式聊天和健康检查路径保持；Demo 仅为空路由聚合 | 静态检查通过，运行未验证 | `src/main.py` 将 API router 挂载到 `/api/v1`；API v1 router 注册 `/chat`、`/health` 和 `/demos`；chat router 使用空路径与 `/stream`；PDF Search router 无业务端点。未启动服务或调用 HTTP API |
| Core 不加载 Agent/Provider；Provider 使用统一 Settings | 通过（源码检查） | `src/core/__init__.py` 只导出 settings；`src/core/config.py` 使用 `parents[2] / ".env"`；Agent/Provider 从 `core.config` 读取配置 |
| Hugging Face Embedding 回退依赖可发现且安装方式明确 | 通过（配置检查） | `pyproject.toml` 声明 `embeddings-fallback` extra，`uv.lock` 收录依赖；README 和缺少依赖时的错误提示均提供 `uv sync --extra embeddings-fallback` |
| SSE 测试源文件位于 integration 目录并引用新入口 | 通过（文件检查）；测试未运行 | `tests/integration/test_chat_stream.py` 导入 `main` 和 `agent.service`；本次未运行 pytest |
| 差异格式 | 通过 | 最新 `git diff --check` 退出码 0；Git 仅提示 `.gitignore`、`pyproject.toml`、`uv.lock` 的 LF/CRLF 转换警告 |
| 原有未提交用户文件保留 | 状态核对通过 | README、pyproject、uv.lock、VS Code 设置和用户文档均保留；`core/proxy.py` 位于 `src/core/proxy.py`；未执行 Git 还原操作 |

## 未覆盖部分

- 未运行 pytest、Python 导入烟测或启动 API；运行时路由清单、SSE 行为和模型回退尚未实测。
- `uv build` 核对了发行包内容，但不代表模块运行时导入或 API 功能通过。
- GitNexus CLI 重试仍因临时依赖 `is-fullwidth-code-point` 缺失失败；MCP `detect_changes` 两次均提示仓库未登记，调用图影响分析未验证。
- 用户修订后的 `src/` 直系领域包布局已由独立审查复核通过；审查指出的 README 指南链接问题已通过创建 `docs/guide/README.md` 解决。
- PDF Search、RAG 与 Memory 的业务实现未完成，按确认范围留待后续。
- `docs/steps.md` 中旧目录规划为用户原有路线图，本次按范围保持不变。