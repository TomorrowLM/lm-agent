# lm-spec 任务简报

- 需求：2026-12-17-directory-restructure-design  流程：standard  节点：实现任务 (implementation)
- 任务：迁移 lm-agent 到 src 领域模块布局 (task-structure)
- 工作区：D:\LM\lm-agent
- 需求目录：docs/design/2026-12-17-directory-restructure-design

## 目标与要求
用户修订后的目标是将 FastAPI 项目迁移到 `src/` 下直接领域包的模块化单体布局；不创建 `src/lm_agent/` 包层。按领域拆分 API、Agent、知识库、记忆和 Provider；Demo 留出用户可编写并接入 API 的路由聚合骨架。

必须完成：
1. 将应用入口迁移至 `src/main.py`，领域包直接位于 `src/` 下；将导入改为 `api.*`、`agent.*`、`core.*` 等顶层包路径；配置 setuptools 包发现与 `main` 模块，并更新 README 启动命令。
2. 将路由迁至 `api/v1/routes/`，聚合为 v1 router，并保留 `/api/v1/chat`、`/api/v1/chat/stream`、`/api/v1/health` 路径与现有响应/SSE 协议。
3. 将 Agent 服务和聊天流编排迁入 `agent/`，事件与 ID 放入 `agent/protocol/`；将 LLM 与 Embedding 适配迁入 `providers/`；配置、SSE、代理相关通用模块留在 `core/`。
4. 将 Pydantic API schema 迁入 `api/v1/schemas/`；把现有 SSE 测试迁到 `tests/integration/` 并更新包导入。
5. 建立 `knowledge/` 和 `memory/` 领域目录的轻量初始化文件；不创建虚构业务实现。
6. 建立 `demos/router.py` 和 `demos/pdf_search/router.py` 路由骨架，并从 `/api/v1/demos` 挂载。Demo 不添加业务端点，用户后续手写。
7. `core/__init__.py` 只导出基础配置；Agent 和 Provider 符号由各自领域包导出。集中配置路径仍指向项目根 `.env`，现有模型变量经 Settings 供 Provider 读取；不得输出或更改密钥值。
8. 保留工作区已有的文档、`core/proxy.py`、应用工厂、配置和其他未提交修改；不覆盖或重置用户改动。

验收标准：
- 源码位于 `src/`，`main.py` 与各领域包直接处于这一层，不存在 `src/lm_agent/`。
- 应用导入使用 `api.*`、`agent.*`、`core.*`、`providers.*` 等顶层领域路径，无 `lm_agent.*`、旧 `models.*` 或旧 `services.*` 引用。
- setuptools 将 `src` 映射为包根，显式打包 `main` 模块并发现各领域包；启动命令对应 `uvicorn main:app`。
- 原有三个 API 路径和 SSE 协议未改；Demo 聚合可接入子路由且无实际 demo 端点。
- `core` 导入不会加载 LangChain Provider；Provider 与 Agent 可从领域包明确导入。
- Git 改动差异无空白错误；完整保留本次任务开始前用户未提交文件的内容。

用户修订记录：原实施结果曾使用 `src/lm_agent/`；用户确认改为 `src/main.py` 与 `src/` 直接领域包。该路径修订覆盖原包导入与启动约定。执行顺序：先移除包层并迁移入口，再改顶层领域导入和 `.env` 定位，然后复核 API/Demo router、测试导入及打包配置。GitNexus 调用图不可用，需以全仓导入搜索及目录/差异检查交叉核对。按本会话指令不运行测试。

## 必须先读取
- 上游产物：design-and-plan(outputs)

## 必须产出
- docs/design/2026-12-17-directory-restructure-design/results/task-structure.md
- 结果文件：docs/design/2026-12-17-directory-restructure-design/results/task-structure.md

## 产出文档骨架
- docs/design/2026-12-17-directory-restructure-design/results/task-structure.md（模板 .spec/templates/standard/task-result.md）

```markdown
# 迁移 lm-agent 到 src 领域模块布局 实现结果

- 需求标识：2026-12-17-directory-restructure-design
- 任务：task-structure
- 记录时间：2026-12-18

## 实现内容

（说明本任务完成的功能与关键实现。）

## 文件变更

| 文件 | 变更内容 |
| --- | --- |
|  |  |

## 验证结果

（记录实际执行的命令、结果及必要的操作证据；未执行的检查明确标记。）

## 未覆盖部分

（记录尚未处理或未验证的范围及原因；无则写「无」。）
```

## 前置能力
- 技能：无
- MCP：无
- 工具：无
  CLI 不安装 MCP，也不修改宿主配置；缺失的必需能力要按 blocked 回传，不得编造资料。

## 范围约束
- 允许修改：`src/**`、旧应用包 `api/**`、`core/**`、`models/**`、`services/**`、根 `main.py`（仅迁移/删除旧位置）、`tests/**`、`README.md`、`pyproject.toml`、任务结果文件。
- 禁止修改：`.env`、`.vscode/**`、`docs/front.md`、`docs/steps.md`、`docs/guide/**`、前端仓库及其文件、`.spec/**`（除 CLI 管理的任务结果输出外）。
- 迁移应保留源文件实现内容；只为导入路径、包初始化和配置读取进行必要调整。不得删除现存未提交内容或使用 Git 还原命令。
- 只修改本任务允许的文件；需要扩大范围时先 blocked 并说明原因。
- 能从源码或既有文档确认的事实，不反问用户。

## 执行状态回报
开始执行和每个重要阶段完成后，调用以下命令回报进度；message 写明当前正在做什么。
```bash
lm-spec task progress task-structure --design 2026-12-17-directory-restructure-design --run-id RUN_ID --message "正在处理……"
lm-spec task progress task-structure --design 2026-12-17-directory-restructure-design --run-id RUN_ID --message "正在运行……" --tool "工具或命令名称"
```
调用长时间工具前先使用带 --tool 的回报；工具返回后再回报结果（不带 --tool）。工具调用等待返回期间不会因心跳间隔而超时。RUN_ID 使用本次派发输出中的运行 ID。

## 完成后必须回写
```bash
lm-spec task submit task-structure --design 2026-12-17-directory-restructure-design --run-id RUN_ID --status succeeded --summary "实际产出与位置"
lm-spec task submit task-structure --design 2026-12-17-directory-restructure-design --run-id RUN_ID --status blocked --reason "缺少什么、需要谁决定"
```
RUN_ID 使用本次派发输出或派发消息中的运行 ID，不能从当前账本推测替换；结论字段 status ∈ succeeded|blocked|failed；succeeded 时 summary 非空且 reason 为空；结果文件必须存在且非空。