#!/usr/bin/env bash
# 远端 Agent 模型切换脚本示例（配合 01-ssh-agent-switcher 快捷指令使用）
# 用法：
#   remote-switch-agent.example.sh set <role> <model>
#   remote-switch-agent.example.sh status
set -euo pipefail

CONFIG_FILE="${AGENT_CONFIG_FILE:-$HOME/.config/my-agents/models.env}"
mkdir -p "$(dirname "$CONFIG_FILE")"
touch "$CONFIG_FILE"

cmd="${1:-status}"
case "$cmd" in
  set)
    role="${2:?缺少角色名，例如 dev / review}"
    model="${3:?缺少目标模型名}"
    tmp="$(mktemp)"
    grep -v "^${role}=" "$CONFIG_FILE" > "$tmp" || true
    printf '%s=%s\n' "$role" "$model" >> "$tmp"
    mv "$tmp" "$CONFIG_FILE"
    echo "${role} -> ${model}"
    ;;
  status)
    if [ ! -s "$CONFIG_FILE" ]; then
      echo "暂无已配置角色"
    else
      cat "$CONFIG_FILE"
    fi
    ;;
  *)
    echo "用法: $0 {set <role> <model>|status}" >&2
    exit 1
    ;;
esac
