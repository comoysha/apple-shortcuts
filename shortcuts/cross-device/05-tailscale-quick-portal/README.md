## Tailscale 内网入口与 AI 用量速查

> 分类：跨端协同 · Tailscale  
> 文件：[`tailscale-quick-portal.shortcut`](tailscale-quick-portal.shortcut)（已通过 `shortcuts sign --mode anyone` 签名，可在 iOS / macOS 直接导入）  
> 构建来源：通用脱敏模板（由 `scripts/export_sanitized.py --mode template` 基于标准动作标识符构建并签名；在拥有完全磁盘访问权限的终端执行 `--mode db` 可按本机原流程再导出）

整合内网服务端口快速打开与 AI 用量只读接口查询，随时在手机端查看自建服务与额度状态。

### 导入参数（`WFWorkflowImportQuestions`）

| 参数 | 说明 |
| --- | --- |
| Tailscale 服务入口 URL | 默认值 `https://your-mac.ts.net:8443` |
| AI 用量接口 URL | 默认值 `https://your-mac.ts.net/api/usage` |

### 动作步骤说明

1. **设定目标 URL**：`https://your-mac.ts.net:8443`
2. **设定目标 URL**：`https://your-mac.ts.net/api/usage`
3. **菜单分支**（Tailscale 快捷入口）：`打开内网控制台端口 / 查询 AI 用量接口`
   - 分支「打开内网控制台端口」
4. **打开目标链接**
   - 分支「查询 AI 用量接口」
5. **发起 HTTP / HTTPS 请求**（方法：GET）
6. **弹出系统通知**

### 配套说明

- 建议仅绑定 Tailscale 私网地址，不要将管理端口暴露至公网。
