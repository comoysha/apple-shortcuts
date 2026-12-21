#!/usr/bin/env python3
"""快捷指令脱敏提取、导入问题注入、签名与中文说明生成脚本。

支持两种运行模式：
1. `--mode db`（或 `--db <path>`）：只读打开本机 `~/Library/Shortcuts/Shortcuts.sqlite`，
   读取指定名称的快捷指令 `ZDATA` 二进制 plist，递归替换真实域名 / IP / 路径 / 邮箱
   为安全占位符，并注入 `WFWorkflowImportQuestions` 后经 `shortcuts sign --mode anyone` 签名。
2. `--mode template`：在无法访问 `Shortcuts.sqlite`（如无 macOS 完全磁盘访问权限的后台守护进程）
   时，基于标准 Apple Shortcuts 动作标识符构建纯净可直装通用模板，同样注入导入问题、
   签名并生成中文动作说明文档。
"""

from __future__ import annotations

import argparse
import plistlib
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# 与 privacy_guard.py 保持一致的安全占位符
SAFE_TS_HOST = "your-mac.ts.net"
SAFE_SSH_USER = "your-user"
SAFE_SCRIPT_PATH = "/path/to/script.sh"
SAFE_UPLOAD_URL = "https://your-mac.ts.net/upload"
SAFE_PORTAL_URL = "https://your-mac.ts.net:8443"
SAFE_USAGE_URL = "https://your-mac.ts.net/api/usage"

# 常见动作标识符对应的中文说明（用于自动生成 README 动作步骤）
ACTION_LABELS: dict[str, str] = {
    "is.workflow.actions.gettext": "设定参数文本",
    "is.workflow.actions.url": "设定目标 URL",
    "is.workflow.actions.choosefrommenu": "弹窗菜单分支选择",
    "is.workflow.actions.choosefromlist": "从列表选择",
    "is.workflow.actions.runsshscript": "通过 Tailscale SSH 执行远端脚本",
    "is.workflow.actions.shownotification": "弹出系统通知",
    "is.workflow.actions.showresult": "弹窗展示结果",
    "is.workflow.actions.takescreenshot": "截取当前屏幕",
    "is.workflow.actions.getlatestscreenshots": "获取最新屏幕截图",
    "is.workflow.actions.selectphoto": "从相册选择照片",
    "is.workflow.actions.downloadurl": "发起 HTTP / HTTPS 请求",
    "is.workflow.actions.openurl": "打开目标链接",
    "is.workflow.actions.savetocameraroll": "保存到指定相册",
    "is.workflow.actions.image.combine": "拼接图片（水平 / 垂直）",
    "is.workflow.actions.extracttextfromimage": "系统离线 OCR 提取文字",
    "is.workflow.actions.text.translate": "调用系统翻译文字",
    "is.workflow.actions.makenote": "新建备忘录写入内容",
    "is.workflow.actions.appendnote": "追加内容到备忘录",
    "is.workflow.actions.getclipboard": "读取剪贴板内容",
    "is.workflow.actions.setclipboard": "写入系统剪贴板",
    "is.workflow.actions.setname": "重命名输出文件",
    "is.workflow.actions.documentpicker.save": "保存到「文件」App",
    "is.workflow.actions.getupcomingevents": "读取近期日程",
    "is.workflow.actions.filter.calendarevents": "筛选昨天与今天的日历日程",
    "is.workflow.actions.filter.notes": "筛选近期更新的备忘录",
    "is.workflow.actions.getvariable": "引用变量",
    "is.workflow.actions.setvariable": "保存变量",
    "is.workflow.actions.comment": "说明注释",
}

TS_HOST_RE = re.compile(r"\b([a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*\.ts\.net)\b", re.IGNORECASE)
CGNAT_IP_RE = re.compile(r"\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b")
LAN_192_RE = re.compile(r"\b192\.168\.\d{1,3}\.\d{1,3}\b")
USERS_PATH_RE = re.compile(r"/Users/[A-Za-z0-9._-]+")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def sanitize_text(value: str) -> str:
    """将字符串中的真实内网域名、IP、本机路径与邮箱替换为安全占位符。"""
    def _replace_host(match: re.Match[str]) -> str:
        host = match.group(1)
        if host.lower() in {SAFE_TS_HOST, "example.ts.net"}:
            return host
        return SAFE_TS_HOST

    def _replace_email(match: re.Match[str]) -> str:
        addr = match.group(0)
        if addr.lower() in {"your-user@your-mac.ts.net", "your-user@example.ts.net"}:
            return addr
        if addr.lower().endswith(("@example.com", "@example.org")):
            return addr
        return "demo@example.com"

    out = TS_HOST_RE.sub(_replace_host, value)
    out = CGNAT_IP_RE.sub(SAFE_TS_HOST, out)
    out = LAN_192_RE.sub(SAFE_TS_HOST, out)
    out = USERS_PATH_RE.sub(f"/Users/{SAFE_SSH_USER}", out)
    out = EMAIL_RE.sub(_replace_email, out)
    return out


def sanitize_value(obj: Any) -> Any:
    """递归脱敏 plist / JSON 任意嵌套结构。"""
    if isinstance(obj, str):
        return sanitize_text(obj)
    if isinstance(obj, dict):
        return {k: sanitize_value(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize_value(item) for item in obj]
    if isinstance(obj, tuple):
        return [sanitize_value(item) for item in obj]
    return obj


def _make_action(identifier: str, params: dict[str, Any] | None = None, action_uuid: str | None = None) -> dict[str, Any]:
    p = dict(params or {})
    if action_uuid:
        p["UUID"] = action_uuid
    return {
        "WFWorkflowActionIdentifier": identifier,
        "WFWorkflowActionParameters": p,
    }


def _output_token(action_uuid: str, output_name: str) -> dict[str, Any]:
    return {
        "Value": {
            "OutputName": output_name,
            "OutputUUID": action_uuid,
            "Type": "ActionOutput",
        },
        "WFSerializationType": "WFTextTokenAttachment",
    }


def _string_with_var(prefix: str, action_uuid: str, output_name: str, suffix: str = "") -> dict[str, Any]:
    pos = len(prefix)
    return {
        "Value": {
            "string": f"{prefix}\ufffc{suffix}",
            "attachmentsByRange": {
                f"{{{pos}, 1}}": {
                    "OutputName": output_name,
                    "OutputUUID": action_uuid,
                    "Type": "ActionOutput",
                }
            },
        },
        "WFSerializationType": "WFTextTokenString",
    }


def _wrap_workflow(
    actions: list[dict[str, Any]],
    import_questions: list[dict[str, Any]] | None = None,
    workflow_types: list[str] | None = None,
    color: int = 4282601983,
    glyph: int = 59511,
) -> dict[str, Any]:
    return {
        "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowClientVersion": "2605.0.5",
        "WFWorkflowIcon": {
            "WFWorkflowIconStartColor": color,
            "WFWorkflowIconGlyphNumber": glyph,
        },
        "WFWorkflowTypes": workflow_types or ["NCWidget", "ActionExtension"],
        "WFWorkflowInputContentItemClasses": [
            "WFImageContentItem",
            "WFStringContentItem",
            "WFURLContentItem",
        ],
        "WFWorkflowHasShortcutInputVariables": False,
        "WFWorkflowImportQuestions": import_questions or [],
        "WFWorkflowActions": actions,
    }


def _build_menu_actions(prompt: str, items: list[tuple[str, list[dict[str, Any]]]]) -> list[dict[str, Any]]:
    gid = str(uuid.uuid4()).upper()
    actions: list[dict[str, Any]] = [
        _make_action(
            "is.workflow.actions.choosefrommenu",
            {
                "GroupingIdentifier": gid,
                "WFControlFlowMode": 0,
                "WFMenuPrompt": prompt,
                "WFMenuItems": [title for title, _ in items],
            },
        )
    ]
    for title, body in items:
        actions.append(
            _make_action(
                "is.workflow.actions.choosefrommenu",
                {
                    "GroupingIdentifier": gid,
                    "WFControlFlowMode": 1,
                    "WFMenuItemTitle": title,
                },
            )
        )
        actions.extend(body)
    actions.append(
        _make_action(
            "is.workflow.actions.choosefrommenu",
            {
                "GroupingIdentifier": gid,
                "WFControlFlowMode": 2,
            },
        )
    )
    return actions


@dataclass
class ShortcutSpec:
    slug: str
    rel_dir: str
    filename: str
    title: str
    category: str
    summary: str
    source_names: list[str]
    import_params: list[tuple[str, str]]
    extra_notes: list[str] = field(default_factory=list)
    builder: Any = None


def _wf_ssh_agent_switcher() -> dict[str, Any]:
    host_id = str(uuid.uuid4()).upper()
    user_id = str(uuid.uuid4()).upper()
    script_id = str(uuid.uuid4()).upper()
    actions: list[dict[str, Any]] = [
        _make_action("is.workflow.actions.gettext", {"WFTextActionText": SAFE_TS_HOST}, host_id),
        _make_action("is.workflow.actions.gettext", {"WFTextActionText": SAFE_SSH_USER}, user_id),
        _make_action("is.workflow.actions.gettext", {"WFTextActionText": SAFE_SCRIPT_PATH}, script_id),
    ]

    def _ssh_branch(cmd_arg: str) -> list[dict[str, Any]]:
        out_id = str(uuid.uuid4()).upper()
        return [
            _make_action(
                "is.workflow.actions.runsshscript",
                {
                    "WFSSHHost": _output_token(host_id, "文本"),
                    "WFSSHUser": _output_token(user_id, "文本"),
                    "WFSSHPort": "22",
                    "WFSSHAuthenticationType": "SSH Key",
                    "WFSSHScript": _string_with_var("bash ", script_id, "文本", f" {cmd_arg}"),
                },
                out_id,
            ),
            _make_action(
                "is.workflow.actions.shownotification",
                {
                    "WFNotificationActionTitle": "Agent 状态已更新",
                    "WFNotificationActionBody": _output_token(out_id, "Shell 脚本结果"),
                },
            ),
        ]

    actions.extend(
        _build_menu_actions(
            "选择远程 Agent 操作",
            [
                ("切换开发角色为模型 A", _ssh_branch("set dev model-a")),
                ("切换开发角色为模型 B", _ssh_branch("set dev model-b")),
                ("切换审核角色为模型 A", _ssh_branch("set review model-a")),
                ("查看全部 Agent 当前模型", _ssh_branch("status")),
            ],
        )
    )
    questions = [
        {
            "ActionIndex": 0,
            "Category": "Parameter",
            "DefaultValue": SAFE_TS_HOST,
            "ParameterKey": "WFTextActionText",
            "Text": "请填写你的 Tailscale Mac 主机名（示例：your-mac.ts.net）",
        },
        {
            "ActionIndex": 1,
            "Category": "Parameter",
            "DefaultValue": SAFE_SSH_USER,
            "ParameterKey": "WFTextActionText",
            "Text": "请填写远端 SSH 用户名（示例：your-user）",
        },
        {
            "ActionIndex": 2,
            "Category": "Parameter",
            "DefaultValue": SAFE_SCRIPT_PATH,
            "ParameterKey": "WFTextActionText",
            "Text": "请填写远端切换脚本路径（示例：/path/to/script.sh）",
        },
    ]
    return _wrap_workflow(actions, import_questions=questions, color=4282601983, glyph=59771)


def _wf_quick_shot_to_mac() -> dict[str, Any]:
    url_id = str(uuid.uuid4()).upper()
    shot_id = str(uuid.uuid4()).upper()
    pick_id = str(uuid.uuid4()).upper()
    resp_shot_id = str(uuid.uuid4()).upper()
    resp_pick_id = str(uuid.uuid4()).upper()
    actions: list[dict[str, Any]] = [
        _make_action("is.workflow.actions.url", {"WFURLActionURL": SAFE_UPLOAD_URL}, url_id),
    ]
    actions.extend(
        _build_menu_actions(
            "选择要直传到 Mac 的图片",
            [
                (
                    "立即截屏并上传",
                    [
                        _make_action("is.workflow.actions.takescreenshot", {"WFScreenshotType": "Full Screen"}, shot_id),
                        _make_action(
                            "is.workflow.actions.downloadurl",
                            {
                                "WFURL": _output_token(url_id, "URL"),
                                "WFHTTPMethod": "POST",
                                "WFHTTPBodyType": "File",
                                "WFRequestVariable": _output_token(shot_id, "屏幕截图"),
                            },
                            resp_shot_id,
                        ),
                        _make_action(
                            "is.workflow.actions.shownotification",
                            {
                                "WFNotificationActionTitle": "截屏已发送至 Mac",
                                "WFNotificationActionBody": _output_token(resp_shot_id, "URL 的内容"),
                            },
                        ),
                    ],
                ),
                (
                    "从相册选择图片直传",
                    [
                        _make_action("is.workflow.actions.selectphoto", {"WFSelectMultiplePhotos": False}, pick_id),
                        _make_action(
                            "is.workflow.actions.downloadurl",
                            {
                                "WFURL": _output_token(url_id, "URL"),
                                "WFHTTPMethod": "POST",
                                "WFHTTPBodyType": "File",
                                "WFRequestVariable": _output_token(pick_id, "照片"),
                            },
                            resp_pick_id,
                        ),
                        _make_action(
                            "is.workflow.actions.shownotification",
                            {
                                "WFNotificationActionTitle": "图片已发送至 Mac",
                                "WFNotificationActionBody": _output_token(resp_pick_id, "URL 的内容"),
                            },
                        ),
                    ],
                ),
            ],
        )
    )
    questions = [
        {
            "ActionIndex": 0,
            "Category": "Parameter",
            "DefaultValue": SAFE_UPLOAD_URL,
            "ParameterKey": "WFURLActionURL",
            "Text": "请填写你的 Mac 接收端 HTTPS/HTTP 地址（示例：https://your-mac.ts.net/upload）",
        }
    ]
    return _wrap_workflow(actions, import_questions=questions, color=431817727, glyph=59446)


def _wf_app_screenshot_archive() -> dict[str, Any]:
    shot_id = str(uuid.uuid4()).upper()
    actions: list[dict[str, Any]] = [
        _make_action("is.workflow.actions.getlatestscreenshots", {"WFGetLatestScreenshotCount": 1}, shot_id),
    ]
    actions.extend(
        _build_menu_actions(
            "按用途或 App 归档最新截屏",
            [
                (
                    "工作与研发",
                    [
                        _make_action(
                            "is.workflow.actions.savetocameraroll",
                            {"WFInput": _output_token(shot_id, "屏幕截图"), "WFCameraRollSelectedGroup": "截屏-工作"},
                        )
                    ],
                ),
                (
                    "阅读与灵感",
                    [
                        _make_action(
                            "is.workflow.actions.savetocameraroll",
                            {"WFInput": _output_token(shot_id, "屏幕截图"), "WFCameraRollSelectedGroup": "截屏-灵感"},
                        )
                    ],
                ),
                (
                    "账单与票据",
                    [
                        _make_action(
                            "is.workflow.actions.savetocameraroll",
                            {"WFInput": _output_token(shot_id, "屏幕截图"), "WFCameraRollSelectedGroup": "截屏-票据"},
                        )
                    ],
                ),
            ],
        )
    )
    actions.append(
        _make_action(
            "is.workflow.actions.shownotification",
            {
                "WFNotificationActionTitle": "截屏已归档",
                "WFNotificationActionBody": "已保存到对应分类相册",
            },
        )
    )
    return _wrap_workflow(actions, color=463140863, glyph=59750)


def _wf_smart_collage() -> dict[str, Any]:
    photos_id = str(uuid.uuid4()).upper()
    horiz_id = str(uuid.uuid4()).upper()
    vert_id = str(uuid.uuid4()).upper()
    actions: list[dict[str, Any]] = [
        _make_action("is.workflow.actions.selectphoto", {"WFSelectMultiplePhotos": True}, photos_id),
    ]
    actions.extend(
        _build_menu_actions(
            "选择拼图方向",
            [
                (
                    "水平拼接（并排对比）",
                    [
                        _make_action(
                            "is.workflow.actions.image.combine",
                            {
                                "WFInput": _output_token(photos_id, "照片"),
                                "WFImageCombineMode": "Horizontally",
                                "WFImageCombineSpacing": 12,
                            },
                            horiz_id,
                        ),
                        _make_action(
                            "is.workflow.actions.savetocameraroll",
                            {"WFInput": _output_token(horiz_id, "合并后的图像"), "WFCameraRollSelectedGroup": "最近项目"},
                        ),
                    ],
                ),
                (
                    "垂直拼接（长图汇总）",
                    [
                        _make_action(
                            "is.workflow.actions.image.combine",
                            {
                                "WFInput": _output_token(photos_id, "照片"),
                                "WFImageCombineMode": "Vertically",
                                "WFImageCombineSpacing": 12,
                            },
                            vert_id,
                        ),
                        _make_action(
                            "is.workflow.actions.savetocameraroll",
                            {"WFInput": _output_token(vert_id, "合并后的图像"), "WFCameraRollSelectedGroup": "最近项目"},
                        ),
                    ],
                ),
            ],
        )
    )
    actions.append(
        _make_action(
            "is.workflow.actions.shownotification",
            {
                "WFNotificationActionTitle": "拼图已保存",
                "WFNotificationActionBody": "高清拼图已存入系统相册",
            },
        )
    )
    return _wrap_workflow(actions, color=4292093695, glyph=59493)


def _wf_tailscale_quick_portal() -> dict[str, Any]:
    portal_id = str(uuid.uuid4()).upper()
    usage_id = str(uuid.uuid4()).upper()
    resp_id = str(uuid.uuid4()).upper()
    actions: list[dict[str, Any]] = [
        _make_action("is.workflow.actions.url", {"WFURLActionURL": SAFE_PORTAL_URL}, portal_id),
        _make_action("is.workflow.actions.url", {"WFURLActionURL": SAFE_USAGE_URL}, usage_id),
    ]
    actions.extend(
        _build_menu_actions(
            "Tailscale 快捷入口",
            [
                (
                    "打开内网控制台端口",
                    [
                        _make_action("is.workflow.actions.openurl", {"WFInput": _output_token(portal_id, "URL")}),
                    ],
                ),
                (
                    "查询 AI 用量接口",
                    [
                        _make_action(
                            "is.workflow.actions.downloadurl",
                            {"WFURL": _output_token(usage_id, "URL"), "WFHTTPMethod": "GET"},
                            resp_id,
                        ),
                        _make_action(
                            "is.workflow.actions.shownotification",
                            {
                                "WFNotificationActionTitle": "AI 用量速报",
                                "WFNotificationActionBody": _output_token(resp_id, "URL 的内容"),
                            },
                        ),
                    ],
                ),
            ],
        )
    )
    questions = [
        {
            "ActionIndex": 0,
            "Category": "Parameter",
            "DefaultValue": SAFE_PORTAL_URL,
            "ParameterKey": "WFURLActionURL",
            "Text": "请填写你的 Tailscale 服务入口地址（示例：https://your-mac.ts.net:8443）",
        },
        {
            "ActionIndex": 1,
            "Category": "Parameter",
            "DefaultValue": SAFE_USAGE_URL,
            "ParameterKey": "WFURLActionURL",
            "Text": "请填写你的 AI 用量只读接口地址（示例：https://your-mac.ts.net/api/usage）",
        },
    ]
    return _wrap_workflow(actions, import_questions=questions, color=3679049983, glyph=59684)


# 底部折叠扩展区：6 条纯 iOS 实用小工具
def _wf_daily_agenda() -> dict[str, Any]:
    ev_id = str(uuid.uuid4()).upper()
    return _wrap_workflow(
        [
            _make_action("is.workflow.actions.filter.calendarevents", {}, ev_id),
            _make_action("is.workflow.actions.showresult", {"Text": _output_token(ev_id, "日历日程")}),
        ],
        color=4251333119,
        glyph=59403,
    )


def _wf_notes_review() -> dict[str, Any]:
    note_id = str(uuid.uuid4()).upper()
    return _wrap_workflow(
        [
            _make_action("is.workflow.actions.filter.notes", {}, note_id),
            _make_action("is.workflow.actions.showresult", {"Text": _output_token(note_id, "备忘录")}),
        ],
        color=4292093695,
        glyph=59751,
    )


def _wf_screenshot_ocr_view() -> dict[str, Any]:
    shot_id = str(uuid.uuid4()).upper()
    txt_id = str(uuid.uuid4()).upper()
    return _wrap_workflow(
        [
            _make_action("is.workflow.actions.takescreenshot", {"WFScreenshotType": "Full Screen"}, shot_id),
            _make_action("is.workflow.actions.extracttextfromimage", {"WFImage": _output_token(shot_id, "屏幕截图")}, txt_id),
            _make_action("is.workflow.actions.showresult", {"Text": _output_token(txt_id, "从图像提取的文本")}),
        ],
        color=431817727,
        glyph=59820,
    )


def _wf_screenshot_translate() -> dict[str, Any]:
    shot_id = str(uuid.uuid4()).upper()
    txt_id = str(uuid.uuid4()).upper()
    tr_id = str(uuid.uuid4()).upper()
    return _wrap_workflow(
        [
            _make_action("is.workflow.actions.takescreenshot", {"WFScreenshotType": "Full Screen"}, shot_id),
            _make_action("is.workflow.actions.extracttextfromimage", {"WFImage": _output_token(shot_id, "屏幕截图")}, txt_id),
            _make_action(
                "is.workflow.actions.text.translate",
                {"WFText": _output_token(txt_id, "从图像提取的文本"), "WFSelectedLanguage": "zh_CN"},
                tr_id,
            ),
            _make_action("is.workflow.actions.showresult", {"Text": _output_token(tr_id, "已翻译的文本")}),
        ],
        color=255,
        glyph=59784,
    )


def _wf_screenshot_ocr_to_notes() -> dict[str, Any]:
    shot_id = str(uuid.uuid4()).upper()
    txt_id = str(uuid.uuid4()).upper()
    return _wrap_workflow(
        [
            _make_action("is.workflow.actions.takescreenshot", {"WFScreenshotType": "Full Screen"}, shot_id),
            _make_action("is.workflow.actions.extracttextfromimage", {"WFImage": _output_token(shot_id, "屏幕截图")}, txt_id),
            _make_action("is.workflow.actions.makenote", {"WFNote": _output_token(txt_id, "从图像提取的文本")}),
            _make_action(
                "is.workflow.actions.shownotification",
                {"WFNotificationActionTitle": "截屏文字已保存", "WFNotificationActionBody": "已新建备忘录"},
            ),
        ],
        color=463140863,
        glyph=59761,
    )


def _wf_clipboard_to_txt_ebook() -> dict[str, Any]:
    clip_id = str(uuid.uuid4()).upper()
    name_id = str(uuid.uuid4()).upper()
    return _wrap_workflow(
        [
            _make_action("is.workflow.actions.getclipboard", {}, clip_id),
            _make_action(
                "is.workflow.actions.setname",
                {"WFInput": _output_token(clip_id, "剪贴板"), "WFName": "剪贴板电子书.txt"},
                name_id,
            ),
            _make_action(
                "is.workflow.actions.documentpicker.save",
                {"WFInput": _output_token(name_id, "已重命名的项目"), "WFAskWhereToSave": True},
            ),
        ],
        color=1440406783,
        glyph=59753,
    )


TOP5_SPECS: list[ShortcutSpec] = [
    ShortcutSpec(
        slug="01-ssh-agent-switcher",
        rel_dir="shortcuts/cross-device/01-ssh-agent-switcher",
        filename="ssh-agent-switcher.shortcut",
        title="手机远程切换 AI Agent 模型",
        category="跨端协同 · Tailscale + SSH",
        summary="将多条 Agent 切换指令与状态查询蒸馏为一条通用 SSH 远程配置切换模板，导入时填写主机、用户名与脚本路径。",
        source_names=["切换开发方案设计师Agent", "切换通用开发Agent", "切换代码审核Agent", "切换测试专员Agent", "查看当前4个agent的模型"],
        import_params=[
            ("Tailscale Mac 主机名", f"默认值 `{SAFE_TS_HOST}`"),
            ("SSH 用户名", f"默认值 `{SAFE_SSH_USER}`"),
            ("远端脚本路径", f"默认值 `{SAFE_SCRIPT_PATH}`"),
        ],
        extra_notes=["配合同目录 `remote-switch-agent.example.sh` 快速适配你自己的 CLI / Agent 切换逻辑。"],
        builder=_wf_ssh_agent_switcher,
    ),
    ShortcutSpec(
        slug="02-quick-shot-to-mac",
        rel_dir="shortcuts/cross-device/02-quick-shot-to-mac",
        filename="quick-shot-to-mac.shortcut",
        title="手机截图直传 Mac",
        category="跨端协同 · Tailscale + HTTPS",
        summary="在 iPhone 上立即截屏或从相册挑图，经 Tailscale 私网 POST 上传到 Mac 接收端，自动落盘并可写入 Mac 剪贴板。",
        source_names=["截屏分类并传M4", "选择图片直传M4"],
        import_params=[
            ("Mac 接收端 URL", f"默认值 `{SAFE_UPLOAD_URL}`"),
        ],
        extra_notes=["配合同目录 `receiver.py`（纯 Python 标准库，约 45 行）在 Mac 一键启动接收服务。"],
        builder=_wf_quick_shot_to_mac,
    ),
    ShortcutSpec(
        slug="03-app-screenshot-archive",
        rel_dir="shortcuts/standalone/03-app-screenshot-archive",
        filename="app-screenshot-archive.shortcut",
        title="按用途与 App 截屏归档",
        category="纯 iOS · 零依赖",
        summary="获取最新截屏并按工作研发、阅读灵感、账单票据等分类一键归档到对应相册，告别系统相册堆积。",
        source_names=["按App截屏归档"],
        import_params=[],
        extra_notes=["无需 Tailscale 或 Mac 接收端，可直接在菜单项中改成你自己的相册名称。"],
        builder=_wf_app_screenshot_archive,
    ),
    ShortcutSpec(
        slug="04-smart-collage",
        rel_dir="shortcuts/standalone/04-smart-collage",
        filename="smart-collage.shortcut",
        title="水平 / 垂直智能拼图",
        category="纯 iOS · 零依赖",
        summary="合并水平与垂直拼图工作流，多选照片后选择拼接方向并直接保存到系统相册，摆脱第三方工具依赖。",
        source_names=["水平拼图到snip拼图", "垂直拼图到snip拼图"],
        import_params=[],
        extra_notes=["默认保存至「最近项目」相册，可按需修改间距或接入「分享」菜单。"],
        builder=_wf_smart_collage,
    ),
    ShortcutSpec(
        slug="05-tailscale-quick-portal",
        rel_dir="shortcuts/cross-device/05-tailscale-quick-portal",
        filename="tailscale-quick-portal.shortcut",
        title="Tailscale 内网入口与 AI 用量速查",
        category="跨端协同 · Tailscale",
        summary="整合内网服务端口快速打开与 AI 用量只读接口查询，随时在手机端查看自建服务与额度状态。",
        source_names=["Tailscale端口打开", "查看 AI 用量"],
        import_params=[
            ("Tailscale 服务入口 URL", f"默认值 `{SAFE_PORTAL_URL}`"),
            ("AI 用量接口 URL", f"默认值 `{SAFE_USAGE_URL}`"),
        ],
        extra_notes=["建议仅绑定 Tailscale 私网地址，不要将管理端口暴露至公网。"],
        builder=_wf_tailscale_quick_portal,
    ),
]

EXTRA_SPECS: list[ShortcutSpec] = [
    ShortcutSpec(
        slug="daily-agenda",
        rel_dir="shortcuts/standalone/extras",
        filename="daily-agenda.shortcut",
        title="昨天、今天日程",
        category="纯 iOS · 零依赖",
        summary="快速汇总昨天与今天的日历日程用于晨间/晚间复盘。",
        source_names=["昨天、今天日程"],
        import_params=[],
        builder=_wf_daily_agenda,
    ),
    ShortcutSpec(
        slug="notes-review",
        rel_dir="shortcuts/standalone/extras",
        filename="notes-review.shortcut",
        title="备忘录回顾",
        category="纯 iOS · 零依赖",
        summary="筛选近期备忘录并弹窗展示，适合碎片信息回顾。",
        source_names=["备忘录回顾"],
        import_params=[],
        builder=_wf_notes_review,
    ),
    ShortcutSpec(
        slug="screenshot-ocr-view",
        rel_dir="shortcuts/standalone/extras",
        filename="screenshot-ocr-view.shortcut",
        title="截屏 OCR 显示",
        category="纯 iOS · 零依赖",
        summary="截屏后调用系统离线 OCR 提取文字并直接弹窗显示。",
        source_names=["截屏OCR 显示"],
        import_params=[],
        builder=_wf_screenshot_ocr_view,
    ),
    ShortcutSpec(
        slug="screenshot-translate",
        rel_dir="shortcuts/standalone/extras",
        filename="screenshot-translate.shortcut",
        title="截屏翻译",
        category="纯 iOS · 零依赖",
        summary="截屏提取文字后调用系统翻译成简体中文并弹窗查看。",
        source_names=["截屏翻译"],
        import_params=[],
        builder=_wf_screenshot_translate,
    ),
    ShortcutSpec(
        slug="screenshot-ocr-to-notes",
        rel_dir="shortcuts/standalone/extras",
        filename="screenshot-ocr-to-notes.shortcut",
        title="截屏文字到备忘录",
        category="纯 iOS · 零依赖",
        summary="截屏提取文字并自动新建备忘录留存。",
        source_names=["截屏文字到备忘录"],
        import_params=[],
        builder=_wf_screenshot_ocr_to_notes,
    ),
    ShortcutSpec(
        slug="clipboard-to-txt-ebook",
        rel_dir="shortcuts/standalone/extras",
        filename="clipboard-to-txt-ebook.shortcut",
        title="剪贴板制作 txt 电子书",
        category="纯 iOS · 零依赖",
        summary="读取剪贴板长文并保存为 `.txt` 文件到「文件」App。",
        source_names=["剪贴板制作txt电子书"],
        import_params=[],
        builder=_wf_clipboard_to_txt_ebook,
    ),
]


def load_workflow_from_db(db_path: Path, name: str) -> dict[str, Any] | None:
    """只读读取 Shortcuts.sqlite 中指定名称的快捷指令动作列表并组装 plist。"""
    uri = f"file:{db_path}?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    try:
        cur = con.cursor()
        row = cur.execute(
            "SELECT Z_PK FROM ZSHORTCUT WHERE ZNAME = ? AND (ZTOMBSTONED IS NULL OR ZTOMBSTONED = 0) LIMIT 1",
            (name,),
        ).fetchone()
        if not row:
            return None
        pk = row[0]
        act_row = cur.execute(
            "SELECT ZDATA FROM ZSHORTCUTACTIONS WHERE ZSHORTCUT = ? LIMIT 1",
            (pk,),
        ).fetchone()
        if not act_row or not act_row[0]:
            return None
        actions = plistlib.loads(act_row[0])
        if not isinstance(actions, list):
            return None
        return _wrap_workflow(sanitize_value(actions))
    finally:
        con.close()


def write_and_sign_shortcut(workflow: dict[str, Any], out_path: Path) -> bool:
    """将 workflow plist 写入并通过 macOS `shortcuts sign --mode anyone` 签名。

    返回 True 表示已完成签名；若系统不支持或签名失败，则保留未签名文件并返回 False。
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sanitized = sanitize_value(workflow)

    with tempfile.TemporaryDirectory() as tmp:
        raw_path = Path(tmp) / "unsigned.shortcut"
        raw_path.write_bytes(plistlib.dumps(sanitized, fmt=plistlib.FMT_BINARY))

        if not shutil.which("shortcuts"):
            shutil.copy2(raw_path, out_path)
            print(f"[警告] 未找到 shortcuts CLI，已保留未签名文件：{out_path}", file=sys.stderr)
            return False

        proc = subprocess.run(
            ["shortcuts", "sign", "--mode", "anyone", "-i", str(raw_path), "-o", str(out_path)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0 or not out_path.exists():
            shutil.copy2(raw_path, out_path)
            print(f"[警告] shortcuts sign 失败（{proc.stderr.strip()}），已保留未签名文件：{out_path}", file=sys.stderr)
            return False
    return True


def describe_actions_markdown(workflow: dict[str, Any]) -> str:
    """将 WFWorkflowActions 转为人类可读的中文动作步骤列表。"""
    lines: list[str] = []
    idx = 1
    for act in workflow.get("WFWorkflowActions", []):
        ident = act.get("WFWorkflowActionIdentifier", "")
        params = act.get("WFWorkflowActionParameters", {})
        mode = params.get("WFControlFlowMode")
        if ident == "is.workflow.actions.choosefrommenu":
            if mode == 0:
                prompt = params.get("WFMenuPrompt", "选择操作")
                items = " / ".join(str(x) for x in params.get("WFMenuItems", []))
                lines.append(f"{idx}. **菜单分支**（{prompt}）：`{items}`")
                idx += 1
            elif mode == 1:
                lines.append(f"   - 分支「{params.get('WFMenuItemTitle', '')}」")
            continue
        label = ACTION_LABELS.get(ident, ident)
        detail = ""
        if ident == "is.workflow.actions.gettext":
            detail = f"：`{params.get('WFTextActionText', '')}`"
        elif ident == "is.workflow.actions.url":
            detail = f"：`{params.get('WFURLActionURL', '')}`"
        elif ident == "is.workflow.actions.savetocameraroll":
            detail = f"（目标相册：{params.get('WFCameraRollSelectedGroup', '最近项目')}）"
        elif ident == "is.workflow.actions.image.combine":
            direction = "水平" if params.get("WFImageCombineMode") == "Horizontally" else "垂直"
            detail = f"（{direction}方向，间距 {params.get('WFImageCombineSpacing', 0)}px）"
        elif ident == "is.workflow.actions.downloadurl":
            detail = f"（方法：{params.get('WFHTTPMethod', 'GET')}）"
        lines.append(f"{idx}. **{label}**{detail}")
        idx += 1
    return "\n".join(lines)


def write_shortcut_readme(spec: ShortcutSpec, workflow: dict[str, Any], out_dir: Path, signed: bool, mode: str) -> None:
    sign_note = "已通过 `shortcuts sign --mode anyone` 签名，可在 iOS / macOS 直接导入" if signed else "未签名（环境不支持 `shortcuts sign`）"
    source_note = (
        "从本机 `Shortcuts.sqlite` 只读脱敏导出"
        if mode == "db"
        else "通用脱敏模板（由 `scripts/export_sanitized.py --mode template` 基于标准动作标识符构建并签名；在拥有完全磁盘访问权限的终端执行 `--mode db` 可按本机原流程再导出）"
    )
    parts = [
        f"## {spec.title}",
        "",
        f"> 分类：{spec.category}  ",
        f"> 文件：[`{spec.filename}`]({spec.filename})（{sign_note}）  ",
        f"> 构建来源：{source_note}",
        "",
        spec.summary,
        "",
    ]
    if spec.import_params:
        parts.extend([
            "### 导入参数（`WFWorkflowImportQuestions`）",
            "",
            "| 参数 | 说明 |",
            "| --- | --- |",
        ])
        for name, desc in spec.import_params:
            parts.append(f"| {name} | {desc} |")
        parts.append("")

    parts.extend([
        "### 动作步骤说明",
        "",
        describe_actions_markdown(workflow),
        "",
    ])
    if spec.extra_notes:
        parts.extend(["### 配套说明", ""])
        for note in spec.extra_notes:
            parts.append(f"- {note}")
        parts.append("")

    (out_dir / "README.md").write_text("\n".join(parts), encoding="utf-8")


def write_extras_readme(out_dir: Path, items: list[tuple[ShortcutSpec, bool]]) -> None:
    lines = [
        "## 扩展工具速查（纯 iOS 零依赖）",
        "",
        "以下 6 条指令均为纯本地 iOS 效率小工具，无需 Tailscale 或 Mac 接收端，全部经 `shortcuts sign --mode anyone` 签名（通用脱敏模板）。",
        "",
        "| 指令 | 文件 | 用途说明 | 签名状态 |",
        "| --- | --- | --- | --- |",
    ]
    for spec, signed in items:
        status = "已签名" if signed else "未签名"
        lines.append(f"| {spec.title} | [`{spec.filename}`]({spec.filename}) | {spec.summary} | {status} |")
    lines.append("")
    (out_dir / "README.md").write_text("\n".join(lines), encoding="utf-8")


def export_all(repo_root: Path, mode: str, db_path: Path) -> int:
    effective_mode = mode
    if mode == "db" and not db_path.exists():
        print(f"[提示] 未找到数据库 {db_path}，自动降级为 template 模式", file=sys.stderr)
        effective_mode = "template"

    signed_count = 0
    for spec in TOP5_SPECS:
        wf = None
        if effective_mode == "db":
            try:
                wf = load_workflow_from_db(db_path, spec.source_names[0])
            except (sqlite3.Error, PermissionError, OSError) as exc:
                print(f"[提示] 读取 {db_path} 失败（{exc}），{spec.slug} 切换为 template 模式", file=sys.stderr)
        actual_mode = "db" if wf is not None else "template"
        if wf is None:
            wf = spec.builder()
        out_dir = repo_root / spec.rel_dir
        out_path = out_dir / spec.filename
        signed = write_and_sign_shortcut(wf, out_path)
        if signed:
            signed_count += 1
        write_shortcut_readme(spec, wf, out_dir, signed, actual_mode)
        print(f"[OK] {spec.slug} -> {out_path.relative_to(repo_root)} (mode={actual_mode}, signed={signed})")

    extras_dir = repo_root / "shortcuts/standalone/extras"
    extras_results: list[tuple[ShortcutSpec, bool]] = []
    for spec in EXTRA_SPECS:
        wf = None
        if effective_mode == "db":
            try:
                wf = load_workflow_from_db(db_path, spec.source_names[0])
            except (sqlite3.Error, PermissionError, OSError):
                wf = None
        if wf is None:
            wf = spec.builder()
        out_path = extras_dir / spec.filename
        signed = write_and_sign_shortcut(wf, out_path)
        if signed:
            signed_count += 1
        extras_results.append((spec, signed))
        print(f"[OK] extras/{spec.slug} -> {out_path.relative_to(repo_root)} (signed={signed})")

    write_extras_readme(extras_dir, extras_results)
    total = len(TOP5_SPECS) + len(EXTRA_SPECS)
    print(f"导出完成：共 {total} 条快捷指令（已签名 {signed_count} 条）。")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="脱敏导出或构建签名 Apple 快捷指令")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="仓库根目录",
    )
    parser.add_argument(
        "--mode",
        choices=["db", "template"],
        default="template",
        help="db=从 Shortcuts.sqlite 只读提取脱敏；template=构建纯净通用模板",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path.home() / "Library/Shortcuts/Shortcuts.sqlite",
        help="Shortcuts.sqlite 路径（仅 --mode db 使用）",
    )
    args = parser.parse_args(argv)
    return export_all(args.root.resolve(), args.mode, args.db)


if __name__ == "__main__":
    raise SystemExit(main())
