## 手机截图直传 Mac

> 分类：跨端协同 · Tailscale + HTTPS  
> 文件：[`quick-shot-to-mac.shortcut`](quick-shot-to-mac.shortcut)（已通过 `shortcuts sign --mode anyone` 签名，可在 iOS / macOS 直接导入）  
> 构建来源：通用脱敏模板（由 `scripts/export_sanitized.py --mode template` 基于标准动作标识符构建并签名；在拥有完全磁盘访问权限的终端执行 `--mode db` 可按本机原流程再导出）

在 iPhone 上立即截屏或从相册挑图，经 Tailscale 私网 POST 上传到 Mac 接收端，自动落盘并可写入 Mac 剪贴板。

### 导入参数（`WFWorkflowImportQuestions`）

| 参数 | 说明 |
| --- | --- |
| Mac 接收端 URL | 默认值 `https://your-mac.ts.net/upload` |

### 动作步骤说明

1. **设定目标 URL**：`https://your-mac.ts.net/upload`
2. **菜单分支**（选择要直传到 Mac 的图片）：`立即截屏并上传 / 从相册选择图片直传`
   - 分支「立即截屏并上传」
3. **截取当前屏幕**
4. **发起 HTTP / HTTPS 请求**（方法：POST）
5. **弹出系统通知**
   - 分支「从相册选择图片直传」
6. **从相册选择照片**
7. **发起 HTTP / HTTPS 请求**（方法：POST）
8. **弹出系统通知**

### 配套说明

- 配合同目录 `receiver.py`（纯 Python 标准库，约 45 行）在 Mac 一键启动接收服务。
