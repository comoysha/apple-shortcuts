# 我的 iOS 个人效率层（apple-shortcuts）

我习惯把 iPhone 的动作按钮和系统分享菜单，变成连接 Mac 与 AI 工作流的随身遥控器。这个仓库公开了我日常高频使用的 11 条 Apple 快捷指令——涉及个人地址的均已改成安装时填写的通用占位符，下载即可使用。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-architecture-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-architecture-light.png">
  <img alt="我的 iOS 个人效率层全景架构图" src="docs/assets/hero-architecture-light.png" width="100%">
</picture>

## 为什么做它

- **先消除摩擦，再谈造工具**：切换模型、把手机截图送到 Mac 剪贴板、按用途归档截图、快速拼图——这些每天都会发生的小动作，不需要专门开发并维护一个 App，用系统原生能力就能做成零负担的随身入口。
- **把复杂留在背后，把简单留给手边**：跨端协同通过 Tailscale 私网与极简接收端串起来，手机侧只保留两下点击；纯本地场景不依赖任何外部服务，装好就能用。
- **公开仓库保持边界与克制**：只挑选通用、可复用的效率指令开源；所有个人主机与路径都改为安装时弹窗填写，涉及私人设备、家庭信息与私有环境的指令不收录在本仓库。

## 目录

- [精选代表作（Top 5）](#精选代表作top-5)
  - [01 · 手机远程切换 AI Agent 模型](#01--手机远程切换-ai-agent-模型)
  - [02 · 手机截图直传 Mac 剪贴板](#02--手机截图直传-mac-剪贴板)
  - [03 · 按用途与 App 截屏归档](#03--按用途与-app-截屏归档)
  - [04 · 水平 / 垂直智能拼图](#04--水平--垂直智能拼图)
  - [05 · Tailscale 内网入口与 AI 用量速查](#05--tailscale-内网入口与-ai-用量速查)
- [更多纯 iOS 扩展工具](#更多纯-ios-扩展工具)
- [怎么开始使用](#怎么开始使用)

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

| 安装时需填入 | 默认占位符 | 说明 |
| --- | --- | --- |
| Tailscale Mac 主机名 | `your-mac.ts.net` | 替换为你的 Mac Tailscale 域名 |
| SSH 用户名 | `your-user` | 替换为远端登录用户名 |
| 远端脚本路径 | `/path/to/script.sh` | 替换为部署在 Mac 上的切换脚本路径 |

---

### 02 · 手机截图直传 Mac 剪贴板

> **跨端协同 · Tailscale + HTTPS** | [下载已签名快捷指令](shortcuts/cross-device/02-quick-shot-to-mac/quick-shot-to-mac.shortcut) | [查看动作步骤说明](shortcuts/cross-device/02-quick-shot-to-mac/README.md) | [Python 接收端参考](shortcuts/cross-device/02-quick-shot-to-mac/receiver.py)

合并「立即截屏上传」与「相册选图直传」两条高频路径。图片经 Tailscale 私网上传至 Mac 上的极简接收端，自动按份数上限轮转落盘并写入系统剪贴板，回到电脑直接粘贴即可。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/card-02-quick-shot-to-mac-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/card-02-quick-shot-to-mac-light.png">
  <img alt="02 手机截图直传 Mac 剪贴板" src="docs/assets/card-02-quick-shot-to-mac-light.png" width="100%">
</picture>

| 安装时需填入 | 默认占位符 | 说明 |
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

合并水平并排对比与垂直长图汇总工作流，使用系统原生图像处理无水印输出至「最近项目」相册，不依赖任何第三方 App。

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

| 安装时需填入 | 默认占位符 | 说明 |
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

## 怎么开始使用

1. **点击导入**：在 iPhone 或 Mac 点击上方任意 `.shortcut` 链接，系统会自动唤起「快捷指令」App 并提示添加。
2. **填写你自己的地址**：仅跨端协同指令会在添加时弹窗询问主机名、用户名或接口地址；纯 iOS 指令免配置，装好即可使用。
3. **关于隐私与范围**：仓库内全部公开指令均为已脱敏的通用模板，不含个人真实地址或敏感配置；涉及个人家庭信息、车辆控制、账号凭据与私有环境的指令均未收录。

## 许可证

基于 [MIT License](LICENSE) 开源发布。
