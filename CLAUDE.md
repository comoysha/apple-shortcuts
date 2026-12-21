# 项目技术规范 (Project Rules)

> 本文件用于在开始新项目时发给 AI 助手（Claude Code / Cowork / ChatGPT / Cursor 等），确保所有项目遵循统一规范。
> 也可直接用作 Claude Code 的 `CLAUDE.md` 文件。

---

> 所有项目共用的工作流规则在 `~/dev-platform/rules/workflow.md`（经用户级规则目录自动加载，这里不用 `@` 导入）；与本文件冲突时以本文件为准。

## 技术栈约束

- **前端 / 全栈 Web 应用**：Next.js + TypeScript + React
- **后端 / 脚本 / AI 相关**：Python 3.11+ + `uv`
- **不要引入上述以外的编程语言**，除非我明确要求
- **不要引入其他包管理器**，Node 侧只用 `pnpm`，Python 侧只用 `uv`

## 包管理器

- **Node.js 项目**：必须使用 `pnpm`，禁止使用 npm 或 yarn
- **Python 项目**：必须使用 `uv` 管理虚拟环境和依赖，禁止使用裸 pip 全局安装
  - 项目初始化时执行 `uv init` 或 `uv venv`
  - 安装依赖用 `uv add`，不要用 `pip install`

## 路径与配置

- **所有路径必须使用相对路径**，禁止硬编码绝对路径
- **敏感配置**（API Key、数据库地址、端口等）放入 `.env` 文件
- 项目根目录必须提供 `.env.example`，列出所有需要的环境变量及说明
- `.env` 必须在 `.gitignore` 中

## 项目结构要求

每个项目根目录必须包含：

1. **README.md** — 包含以下内容：
   - 一句话说明项目功能
   - 安装步骤（从 clone 到能运行，不超过 5 步）
   - 启动命令
   - 环境变量说明（或指向 `.env.example`）
   - 使用的技术栈与包管理器说明

2. **依赖声明文件**：
   - Node.js: `package.json` + `pnpm-lock.yaml`
   - Python: `pyproject.toml` + `uv.lock`

3. **.gitignore** — 至少排除：
   - `node_modules/`
   - `.venv/` 或 `venv/`
   - `.env`
   - `__pycache__/`
   - `.DS_Store`

## 开发规范

- 如果项目有后端服务，**改了代码后给我测试时，要自动重启服务**
- 代码注释使用中文
- Git commit message 使用中文
- 如果需要数据库，优先使用 SQLite（除非有明确的并发/规模需求）
- 如果需要定时任务，优先使用 cron（`crontab -e`）或系统原生方案；只有任务需要常驻后台守护进程时，才考虑 launchd 的 plist 方案
- 不要引入 APScheduler、Celery、node-cron 等额外的任务调度框架，除非项目本身就是任务调度系统

## 火山引擎环境变量规范（跨项目统一）

> 火山引擎(Volcengine)在多个项目里键名漂移严重(同一个 TOS Access Key 出现过
> `TOS_ACCESS_KEY` / `TOS_ACCESS_KEY_ID` / `VOLC_TOS_ACCESS_KEY_ID` 三种写法)。
> **新项目一律采用下表的 `VOLC_` 前缀官方键名;老项目逐步对齐。** 这是迁移到共享
> 库(toolkit-core)的隐形前置——键名不统一,适配器没法复用。

| 服务 | 键名 | 说明 |
| --- | --- | --- |
| **TOS 对象存储** | `VOLC_TOS_ACCESS_KEY_ID` | Access Key ID |
| | `VOLC_TOS_SECRET_ACCESS_KEY` | Secret Access Key |
| | `VOLC_TOS_BUCKET` | 存储桶名 |
| | `VOLC_TOS_REGION` | 区域(可选,默认 `cn-north-1`) |
| | `VOLC_TOS_ENDPOINT` | 端点(可选) |
| **方舟 Ark 大模型(LLM)** | `VOLC_ARK_API_KEY` | API Key |
| | `VOLC_ARK_MODEL_ID` | 模型 ID / endpoint id |
| | `VOLC_ARK_BASE_URL` | 接入点(可选,默认 `https://ark.cn-beijing.volces.com/api/v3`) |
| **语音识别 ASR** | `VOLC_APP_ID` | 语音服务 APP ID |
| | `VOLC_ACCESS_TOKEN` | 语音服务 Access Token |

规则：

- **统一前缀**：所有火山引擎相关变量以 `VOLC_` 开头,再按服务二级命名(`VOLC_TOS_*` / `VOLC_ARK_*` / ASR 的 `VOLC_APP_ID`/`VOLC_ACCESS_TOKEN`)。
- **禁止再用旧变体**：`TOS_ACCESS_KEY` / `TOS_ACCESS_KEY_ID` / `VOLCENGINE_MODEL` / `ARK_MODEL_ID` / `ARK_MODEL` 等历史写法不要在新代码里出现。
- **非火山的 provider 不套 `VOLC_` 前缀**：如 OpenRouter 用 `OPENROUTER_API_KEY` / `OPENROUTER_BASE_URL` / `OPENROUTER_MODEL`。
- 选择默认 provider 用 `DEFAULT_LLM_PROVIDER`(`openrouter` | `volcengine`)、`DEFAULT_STORAGE_PROVIDER`(`tos`)。

## 飞书通知规范（跨项目统一）

- 所有项目的关键节点通知（告警 / 恢复 / 待办 / 汇总 / 长任务完成）都发到同一个飞书群，走自定义机器人 webhook。
- 键名统一用 `FEISHU_NOTIFY_WEBHOOK`，留空即不发；webhook URL 等同密钥，只放 `.env`。
- 消息格式、发送规则、降噪要求和可直接复制的 Python / TypeScript / Shell 实现见底座的标准 `~/dev-platform/templates/feishu-notify/feishu-notify-standard.md`。
  项目真要接通知时，按标准第 0 节把它复制到本项目的 `docs/feishu-notify-standard.md`，之后以项目里那份为准。

## 管理后台规范（跨项目统一）

- 管理员 / 运营用的内部页面先识别项目设计系统，开发与审阅优先按其组件和页面范式执行，缺少组件先按该系统补齐；没有自有设计系统时必须用 Tabler 兜底，照底座规范 `~/dev-platform/rules/admin-ui.md`；面向最终用户的产品界面不受此限。

## 日志与持久化存储上限红线

- **容器与反代日志必须有轮转上限**：Docker Compose 每个 service 须配置 `logging.options.max-size` 与 `max-file`；Caddyfile 使用 `output file` 时须在同一 `log { ... }` 块内配置 `roll_size` 与 `roll_keep`（或 `roll_keep_for`）。
- **代码中禁止无限追加写文件日志**：Python 优先写到 stdout/stderr 或使用 `RotatingFileHandler` / `TimedRotatingFileHandler`（禁止裸用 `logging.FileHandler` 或 `basicConfig(filename=...)`）；Node/JS/TS 禁止直接用 `appendFile` / `appendFileSync` / `createWriteStream` 写入 `.log`；Shell 禁止用 `>>` 无限追加 `.log`。
- **备份、缓存与只增不删流水表必须设计淘汰机制**：新增持久化目录或事件/日志/流水数据库表时，须同步设计容量上限、份数上限或定期清理策略。

## 禁止事项

- ❌ 不要把 `node_modules/` 或 `.venv/` 提交到 Git
- ❌ 不要在代码中硬编码密钥、密码、Token
- ❌ 不要使用 `npm` 或 `yarn`
- ❌ 不要全局安装项目依赖库（全局只装命令行工具）
- ❌ 不要在没有说明的情况下引入新的语言或框架
