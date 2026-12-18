# 迁移 lm-agent 到 src 领域模块布局 实现结果

- 需求标识：2026-12-17-directory-restructure-design
- 任务：task-structure
- 记录时间：2026-12-18

## 实现内容

- 按用户确认移除 `src/lm_agent/` 包层；应用入口位于 `src/main.py`，领域包直接位于 `src/` 下。
- 将 API 路由整理到 `api/v1/routes/`，新增 v1 路由聚合，并保持现有 `/api/v1/chat`、`/api/v1/chat/stream`、`/api/v1/health` 路径。
- 将聊天服务、SSE 编排与协议 ID/事件分别归入 `agent/` 和 `agent/protocol/`；将聊天模型与 Embedding 适配器归入 `providers/`。
- 将配置、SSE 序列化、代理和依赖解析迁入 `core/`。配置路径更新为从新位置定位项目根目录的 `.env`；GLM 配置进入 Settings，Provider 通过 Settings 读取配置。
- 创建 `knowledge/` 和 `memory/` 扩展包。
- 创建 Demo 路由汇总器和 PDF Search 空路由骨架，并在 API v1 以 `/demos` 挂载；没有加入业务端点，用户可在场景目录继续编写。
- 将现有流式测试迁至 `tests/integration/` 并更新导入路径。
- 更新 setuptools `src` 包发现、显式 `main` 模块打包、README 目录说明和 `uvicorn main:app` 启动命令。`core/__init__.py` 保持轻量，Agent/Provider 由领域包导出。
- 保留已有 `docs/front.md`、`docs/steps.md`、`core/proxy.py` 和其他未提交改动；本次未修改前端项目。
- 根据独立审查补充 `embeddings-fallback` 可选 extra；在缺失可选包时给出安装提示，并在 README 记录启用命令。
- 用户确认不需要 `src/lm_agent/` 层后，将所有领域包移到 `src/` 直系位置，导入切换为 `api.*`、`agent.*` 等顶层包；配置入口改为 `uvicorn main:app`。

## 文件变更

| 文件/目录 | 变更内容 |
| --- | --- |
| `src/` | 应用入口 `main.py` 与 API v1、Agent、协议、Provider、core、knowledge、memory、demos 直系领域包 |
| `tests/integration/test_chat_stream.py` | 原测试迁移并改用新包导入 |
| `pyproject.toml` | setuptools 将 `src` 映射为包根，打包顶层 `main` 并发现直系领域包；增加可选 `embeddings-fallback` extra |
| `uv.lock` | 锁定可选 Embedding 回退依赖 |
| `README.md` | 更新架构、目录、启动命令及 Embedding 回退依赖安装说明 |
| 根 `api/`、`core/`、`models/`、`services/`、`main.py` | 源模块已迁走，旧包入口移除 |
| `.spec/`、`docs/design/2026-12-17-directory-restructure-design/` | lm-spec 流程配置及本次需求、方案、任务与结果记录 |

## 验证结果

- `git diff --check`：通过，无空白错误。
- `uv lock`：为可选 `embeddings-fallback` extra 更新锁文件，解析 79 个包。
- `uv lock --check`：通过，最新输出 `Resolved 79 packages in 1ms`。
- `uv build --out-dir <系统临时目录>`：源分发包和 wheel 均构建成功；wheel 内容包含 `main.py` 及各直接领域包。构建生成的 `src/lm_agent.egg-info` 已清理。
- 全仓 Python 导入搜索：无 `lm_agent.*`、旧 `models.*` 或旧 `services.*` 导入；API/Core/Agent 等顶层领域包导入符合修订布局；旧应用包目录不存在。
- 直接包布局的打包核对：构建日志显示顶层 `main.py`、`api/`、`agent/`、`core/`、`demos/`、`knowledge/`、`memory/` 和 `providers/` 均进入 wheel。
- 目录和路由源码检查：应用入口及领域包直接位于 `src/`，现有三个 API 路由仍由 v1 聚合器注册；Demo 聚合器接入了空的 PDF Search router，未增加虚构接口。
- `src/core/config.py` 使用 `parents[2]` 定位项目根 `.env`；本次未读取或输出密钥值。
- 独立 diff review：此前发现并修复可选 Embedding 依赖未声明和 README 旧包名说明；用户确认去掉 `src/lm_agent` 层后，第二轮独立审查对直系领域包布局给出 PASS，唯一 Minor（指南索引链接）已由创建指南入口页解决。
- GitNexus 索引：未验证。`npx gitnexus analyze --index-only` 重试仍因临时依赖 `is-fullwidth-code-point` 缺失而失败；MCP `detect_changes` 两次均提示本仓库未登记。
- 测试：未运行。

## 未覆盖部分

- PDF Search 上传、切分、Embedding、向量检索及回答业务未实现，按用户要求留待用户编写。
- RAG 与记忆仅建立包边界，尚无真实业务实现；项目使用顶层领域包导入，未验证其与其他 Python 项目同名包的冲突情况。
- `docs/steps.md` 中的长期路线图仍保留其原始推荐结构；它是用户已有规划文档，本次按范围未覆盖其内容。
- 未执行 Python 测试或启动服务。