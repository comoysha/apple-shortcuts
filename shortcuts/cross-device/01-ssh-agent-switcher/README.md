## 手机远程切换 AI Agent 模型

> 分类：跨端协同 · Tailscale + SSH  
> 文件：[`ssh-agent-switcher.shortcut`](ssh-agent-switcher.shortcut)（已通过 `shortcuts sign --mode anyone` 签名，可在 iOS / macOS 直接导入）  
> 构建来源：通用脱敏模板（由 `scripts/export_sanitized.py --mode template` 基于标准动作标识符构建并签名；在拥有完全磁盘访问权限的终端执行 `--mode db` 可按本机原流程再导出）

将多条 Agent 切换指令与状态查询蒸馏为一条通用 SSH 远程配置切换模板，导入时填写主机、用户名与脚本路径。

### 导入参数（`WFWorkflowImportQuestions`）

| 参数 | 说明 |
| --- | --- |
| Tailscale Mac 主机名 | 默认值 `your-mac.ts.net` |
| SSH 用户名 | 默认值 `your-user` |
| 远端脚本路径 | 默认值 `/path/to/script.sh` |

### 动作步骤说明

1. **设定参数文本**：`your-mac.ts.net`
2. **设定参数文本**：`your-user`
3. **设定参数文本**：`/path/to/script.sh`
4. **菜单分支**（选择远程 Agent 操作）：`切换开发角色为模型 A / 切换开发角色为模型 B / 切换审核角色为模型 A / 查看全部 Agent 当前模型`
   - 分支「切换开发角色为模型 A」
5. **通过 Tailscale SSH 执行远端脚本**
6. **弹出系统通知**
   - 分支「切换开发角色为模型 B」
7. **通过 Tailscale SSH 执行远端脚本**
8. **弹出系统通知**
   - 分支「切换审核角色为模型 A」
9. **通过 Tailscale SSH 执行远端脚本**
10. **弹出系统通知**
   - 分支「查看全部 Agent 当前模型」
11. **通过 Tailscale SSH 执行远端脚本**
12. **弹出系统通知**

### 配套说明

- 配合同目录 `remote-switch-agent.example.sh` 快速适配你自己的 CLI / Agent 切换逻辑。
