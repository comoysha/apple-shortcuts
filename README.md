# 我的 iOS 个人效率层（apple-shortcuts）

把 iPhone 动作按钮与系统分享菜单，打造成直连 Mac、Tailscale 私网与 AI 研发工作流的零摩擦遥控层。仓库内所有 `.shortcut` 文件均已完成脱敏参数化并经 `shortcuts sign --mode anyone` 签名，配合中文动作步骤文档与自动化隐私守卫，零硬编码隐私地址。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-architecture-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-architecture-light.png">
  <img alt="我的 iOS 个人效率层全景架构图" src="docs/assets/hero-architecture-light.png" width="100%">
</picture>

## 目录

- [精选代表作（Top 5）](#精选代表作top-5)
  - [01 · 手机远程切换 AI Agent 模型](#01--手机远程切换-ai-agent-模型)
  - [02 · 手机截图直传 Mac 剪贴板](#02--手机截图直传-mac-剪贴板)
  - [03 · 按用途与 App 截屏归档](#03--按用途与-app-截屏归档)
  - [04 · 水平 / 垂直智能拼图](#04--水平--垂直智能拼图)
  - [05 · Tailscale 内网入口与 AI 用量速查](#05--tailscale-内网入口与-ai-用量速查)
- [更多纯 iOS 扩展工具（折叠）](#更多纯-ios-扩展工具)
- [导入与安全脱敏说明](#导入与安全脱敏说明)
- [本地维护与重新渲染](#本地维护与重新渲染)

---

## 精选代表作（Top 5）

### 01 · 手机远程切换 AI Agent 模型

> **跨端协同 · Tailscale + SSH** | [下载已签名快捷指令](shortcuts/cross-device/01-ssh-agent-switcher/ssh-agent-switcher.shortcut) | [查看动作步骤说明](shortcuts/cross-device/01-ssh-agent-switcher/README.md) | [远端脚本示例](shortcuts/cross-device/01-ssh-agent-switcher/remote-switch-agent.example.sh)

出门在外不想打开电脑时，在 iPhone 上点两下即可通过 Tailscale SSH 切换 Mac 上多 Agent 角色的目标模型配置，并实时回显当前生效状态。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/card-01-ssh-agent-switcher-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/card-01-ssh-agent-switcher-light.png">
  <img alt="01 手机远程切换 AI Agent 模型" src="docs/assets/card-01-ssh-agent-switcher-light.png" width="100%">
</picture>

| 导入参数（`WFWorkflowImportQuestions`） | 默认占位符 | 说明 |
| --- | --- | --- |
| Tailscale Mac 主机名 | `your-mac.ts.net` | 替换为你的 Mac Tailscale 域名 |
| SSH 用户名 | `your-user` | 替换为远端登录用户名 |
| 远端脚本路径 | `/path/to/script.sh` | 替换为部署在 Mac 上的切换脚本路径 |

---

### 02 · 手机截图直传 Mac 剪贴板

> **跨端协同 · Tailscale + HTTPS** | [下载已签名快捷指令](shortcuts/cross-device/02-quick-shot-to-mac/quick-shot-to-mac.shortcut) | [查看动作步骤说明](shortcuts/cross-device/02-quick-shot-to-mac/README.md) | [Python 接收端参考](shortcuts/cross-device/02-quick-shot-to-mac/receiver.py)

合并「立即截屏上传」与「相册选图直传」两条高频路径。图片经 Tailscale 私网 POST 上传至 Mac 极简接收端，自动按份数上限轮转落盘并写入系统剪贴板。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/card-02-quick-shot-to-mac-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/card-02-quick-shot-to-mac-light.png">
  <img alt="02 手机截图直传 Mac 剪贴板" src="docs/assets/card-02-quick-shot-to-mac-light.png" width="100%">
</picture>

| 导入参数（`WFWorkflowImportQuestions`） | 默认占位符 | 说明 |
| --- | --- | --- |
| Mac 接收端 URL | `https://your-mac.ts.net/upload` | 替换为你的私网接收端地址（建议搭配 `tailscale serve`） |

---

### 03 · 按用途与 App 截屏归档

> **纯 iOS · 零依赖** | [下载已签名快捷指令](shortcuts/standalone/03-app-screenshot-archive/app-screenshot-archive.shortcut) | [查看动作步骤说明](shortcuts/standalone/03-app-screenshot-archive/README.md)

自动获取最新截屏并按工作研发、阅读灵感、账单票据等用途归入专属相册，纯本地动作免配置，即装即用。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/card-03-app-screenshot-archive-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/card-03-app-screenshot-archive-light.png">
  <img alt="03 按用途与 App 截屏归档" src="docs/assets/card-03-app-screenshot-archive-light.png" width="100%">
</picture>

---

### 04 · 水平 / 垂直智能拼图

> **纯 iOS · 零依赖** | [下载已签名快捷指令](shortcuts/standalone/04-smart-collage/smart-collage.shortcut) | [查看动作步骤说明](shortcuts/standalone/04-smart-collage/README.md)

合并水平并排对比与垂直长图汇总工作流，去除第三方专有路径依赖，使用系统原生图像处理无水印输出至「最近项目」相册。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/card-04-smart-collage-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/card-04-smart-collage-light.png">
  <img alt="04 水平 / 垂直智能拼图" src="docs/assets/card-04-smart-collage-light.png" width="100%">
</picture>

---

### 05 · Tailscale 内网入口与 AI 用量速查

> **跨端协同 · Tailscale** | [下载已签名快捷指令](shortcuts/cross-device/05-tailscale-quick-portal/tailscale-quick-portal.shortcut) | [查看动作步骤说明](shortcuts/cross-device/05-tailscale-quick-portal/README.md)

把常用内网控制台端口跳转与 AI 用量只读接口查询收口到同一个菜单，无需死记端口号，仅在 Tailscale 私网内访问。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/card-05-tailscale-quick-portal-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/card-05-tailscale-quick-portal-light.png">
  <img alt="05 Tailscale 内网入口与 AI 用量速查" src="docs/assets/card-05-tailscale-quick-portal-light.png" width="100%">
</picture>

| 导入参数（`WFWorkflowImportQuestions`） | 默认占位符 | 说明 |
| --- | --- | --- |
| Tailscale 服务入口 URL | `https://your-mac.ts.net:8443` | 替换为你的内网控制台地址 |
| AI 用量接口 URL | `https://your-mac.ts.net/api/usage` | 替换为你的只读用量统计接口 |

---

## 更多纯 iOS 扩展工具

<details>
<summary>展开查看 6 条纯本地 iOS 实用指令速查表（全部已签名）</summary>

<br>

| 指令名称 | 分类 | 功能简介 | 下载 |
| --- | --- | --- | --- |
| 昨天、今天日程 | 纯 iOS · 零依赖 | 快速汇总昨天与今天的日历日程用于复盘 | [daily-agenda.shortcut](shortcuts/standalone/extras/daily-agenda.shortcut) |
| 备忘录回顾 | 纯 iOS · 零依赖 | 筛选近期备忘录并弹窗展示 | [notes-review.shortcut](shortcuts/standalone/extras/notes-review.shortcut) |
| 截屏 OCR 显示 | 纯 iOS · 零依赖 | 截屏后调用系统离线 OCR 提取文字并弹窗显示 | [screenshot-ocr-view.shortcut](shortcuts/standalone/extras/screenshot-ocr-view.shortcut) |
| 截屏翻译 | 纯 iOS · 零依赖 | 截屏提取文字后调用系统翻译成简体中文 | [screenshot-translate.shortcut](shortcuts/standalone/extras/screenshot-translate.shortcut) |
| 截屏文字到备忘录 | 纯 iOS · 零依赖 | 截屏提取文字并自动新建备忘录留存 | [screenshot-ocr-to-notes.shortcut](shortcuts/standalone/extras/screenshot-ocr-to-notes.shortcut) |
| 剪贴板制作 txt 电子书 | 纯 iOS · 零依赖 | 读取剪贴板长文并保存为 `.txt` 至「文件」App | [clipboard-to-txt-ebook.shortcut](shortcuts/standalone/extras/clipboard-to-txt-ebook.shortcut) |

完整说明见 [`shortcuts/standalone/extras/README.md`](shortcuts/standalone/extras/README.md)。

</details>

---

## 导入与安全脱敏说明

1. **一键导入**：在 iPhone 或 Mac 点击上方 `.shortcut` 下载链接，系统将自动唤起「快捷指令」App 并提示添加。
2. **参数填写**：跨端指令内置原生 `WFWorkflowImportQuestions`，添加时会弹窗提示你填入自己的 Tailscale 主机名、SSH 用户名、脚本路径或接收端 URL。
3. **当前版本构建说明**：本版仓库内预置的 `.shortcut` 文件为基于标准 Apple Shortcuts 动作标识符构建并经 `shortcuts sign --mode anyone` 签名的**纯净通用脱敏模板**（零个人地址与隐私残留）。在拥有 macOS「完全磁盘访问权限」的终端中，可使用 `python3 scripts/export_sanitized.py --mode db` 按本机 `Shortcuts.sqlite` 只读脱敏重导出。
4. **隐私守卫**：仓库内置 [`scripts/privacy_guard.py`](scripts/privacy_guard.py)，每次校验同时扫描全仓文本文件与 `.shortcut` 二进制 plist / `AEA1` 签名包，拦截真实 `*.ts.net`（白名单仅放行 `your-mac.ts.net` 与 `example.ts.net`）、`100.64.0.0/10` / `192.168.*` 内网 IP、非占位符 `/Users/` 路径、真实邮箱、凭据密钥，以及 `README.md` 和展示图模板中的任何 Emoji 字符。
5. **敏感内容不入库**：密码/邮箱管理、个人家庭信息、车辆控制、代理切换与私有本地自动化脚本均已明确排除在公开仓库之外。

## 本地维护与重新渲染

本项目主要使用 Python 3.11+ 标准库、macOS 自带 `shortcuts` CLI 与无头 Chrome/Playwright 渲染管线，克隆后可直接运行（无需额外安装 Python 依赖）：

```bash
# 1. 运行隐私词表与零 Emoji 守卫
python3 scripts/privacy_guard.py

# 2. 运行单元测试
python3 -m unittest discover -s tests

# 3. 重新生成通用脱敏并签名的 .shortcut 文件（或在有 FDA 权限的终端加 --mode db）
python3 scripts/export_sanitized.py --mode template

# 4. 重新渲染 docs/assets/ 下 12 张亮/暗双模式 2x 高清 Bento 图（复用底座 browser.cjs）
python3 scripts/render_cards.py --issue MU-890
```

如需添加个人专属隐私词条进行本地额外拦截，可在仓库根目录创建 `.privacy_words.local`（已加入 `.gitignore`，每行一个词）或设置环境变量 `PRIVACY_GUARD_EXTRA_WORDS`。

## 许可证

基于 [MIT License](LICENSE) 开源发布。
