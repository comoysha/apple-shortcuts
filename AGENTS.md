# AGENTS.md

本项目：个人 iOS 效率层开源仓库（`apple-shortcuts`），沉淀脱敏可直装的 Apple 快捷指令（含跨端 Tailscale 协同与纯 iOS 本地工具）、可读动作文档、隐私词表守卫脚本与高颜值中文图形化 README。

## 先读这些

1. 本项目的技术规范：[`CLAUDE.md`](CLAUDE.md)。
2. 底座配置：[`dev-platform.json`](dev-platform.json)（本地简易项目，默认基准分支 `main`）。
3. 所有项目共用的任务规则：`~/.local/share/dev-platform/current/rules/workflow.md`。

## 验收与合并闸约定

- 开发完成并提交推送后，**验收必须运行** `~/.local/share/dev-platform/current/tools/merge/gate.py prepare`（会自动执行 `python3 scripts/privacy_guard.py && python3 -m unittest discover -s tests`）。
- 视觉卡片渲染统一复用底座浏览器入口 `node ~/.local/share/dev-platform/current/tools/browser/browser.cjs --issue MU-<n> --headless --script <绝对路径>`，禁止自行安装 Playwright / Chrome。

## 本项目特有的红线与约定

1. **零隐私泄露铁律（公开仓库）**：严禁提交任何真实 Tailscale 域名（`*.ts.net`）、内网 IP（`100.x` / `192.168.x`）、本机绝对路径（`/Users/<name>`）、真实邮箱、API Key、SSH 用户名/密码、家人姓名或未脱敏的原始 `.shortcut` 文件。所有导出与提交前必须通过 `python3 scripts/privacy_guard.py`。
2. **Tailscale 强耦合指令脱敏规范**：所有涉及主机地址、端口、SSH 主机/用户/脚本路径的指令，必须通过 iOS 原生「导入问题（`WFWorkflowImportQuestions`）」参数化占位符（如 `your-mac.ts.net`），不得保留任何个人真实地址。
3. **视觉与图标规范**：README 全中文展示；所有展示图（Hero 与代表作卡片）采用 Apple 极简 Bento 风格，亮/暗双模式 2x PNG 渲染（GitHub `<picture>` 自适应），**严禁使用任何 Emoji，全部图标统一使用单色极简 SVG**。
