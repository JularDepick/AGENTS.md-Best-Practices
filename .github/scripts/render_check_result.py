#!/usr/bin/env python3
"""Render a check_src.py JSON report as GitHub Actions annotations and a job summary."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MAX_ANNOTATIONS = 10


def escape_data(value: str) -> str:
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def escape_property(value: str) -> str:
    return escape_data(value).replace(":", "%3A").replace(",", "%2C")


def cell(value: object) -> str:
    return str(value).replace("\\", "\\\\").replace("|", "\\|").replace("\r", " ").replace("\n", "<br>")


def inline_code(value: object) -> str:
    text = str(value).replace("\r", " ").replace("\n", "<br>").replace("|", "\\|")
    runs = re.findall(r"`+", text)
    fence = "`" * (max((len(run) for run in runs), default=0) + 1)
    padding = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{padding}{text}{padding}{fence}"


def validate_report(result: Any) -> dict[str, Any]:
    if not isinstance(result, dict):
        raise ValueError("报告顶层必须是对象")
    if not isinstance(result.get("ok"), bool):
        raise ValueError("ok 必须是布尔值")
    scope = result.get("scope")
    if scope is not None and not isinstance(scope, str):
        raise ValueError("scope 必须是字符串或 null")
    leaves = result.get("checked_leaves")
    if not isinstance(leaves, list) or any(not isinstance(leaf, str) for leaf in leaves):
        raise ValueError("checked_leaves 必须是字符串数组")
    errors = result.get("errors")
    if not isinstance(errors, list):
        raise ValueError("errors 必须是数组")
    for index, error in enumerate(errors):
        if not isinstance(error, dict):
            raise ValueError(f"errors[{index}] 必须是对象")
        for key in ("code", "message"):
            if not isinstance(error.get(key), str):
                raise ValueError(f"errors[{index}].{key} 必须是字符串")
        path = error.get("path")
        if path is not None and not isinstance(path, str):
            raise ValueError(f"errors[{index}].path 必须是字符串")
    if "full_check" in result and not isinstance(result["full_check"], bool):
        raise ValueError("full_check 必须是布尔值")
    return result


def scope_label(result: dict[str, Any]) -> str:
    if result.get("scope") == "changed":
        return "PR 变动范围"
    return "全量"


def render_summary(result: dict[str, Any]) -> str:
    checked = result.get("checked_leaves") or []
    errors = result.get("errors") or []
    lines = ["## 收录校验结果", "", f"状态: **{'通过' if result.get('ok') else '未通过'}**", ""]
    lines.append(f"- 检查范围: {scope_label(result)}")
    lines.append(f"- 检查叶目录: {len(checked)}")
    lines.append(f"- 错误数量: {len(errors)}")
    if result.get("full_check"):
        lines.append("- 触发全量校验: 校验脚本或工作流发生改动")
    if checked:
        lines.extend(["", "检查的叶目录:", ""])
        lines.extend(f"- {inline_code(leaf)}" for leaf in checked)
    if errors:
        lines.extend(["", "### 错误", "", "| 错误码 | 路径 | 说明 |", "|:---:|:---:|:---:|"])
        for error in errors:
            path = error.get("path") or "-"
            lines.append(f"| {inline_code(error.get('code', ''))} | {inline_code(path)} | {cell(error.get('message', ''))} |")
    lines.append("")
    return "\n".join(lines)


def render_annotations(result: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    for error in (result.get("errors") or [])[:MAX_ANNOTATIONS]:
        code = str(error.get("code", "error"))
        properties = [f"title={escape_property('收录校验 ' + code)}"]
        path = error.get("path")
        if path:
            properties.insert(0, f"file={escape_property(str(path))}")
        message = escape_data(str(error.get("message", "")))
        lines.append(f"::error {','.join(properties)}::{message}")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="check_src.py 的 JSON 输出文件")
    parser.add_argument("--summary", type=Path, help="追加 Markdown 摘要的目标文件")
    args = parser.parse_args()
    try:
        result = validate_report(json.loads(args.report.read_text(encoding="utf-8")))
        markdown = render_summary(result)
        annotations = render_annotations(result)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"::error title=校验报告读取失败::{escape_data(str(exc))}")
        return 1
    if args.summary:
        try:
            with args.summary.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(markdown)
        except OSError as exc:
            print(f"::error title=校验摘要写入失败::{escape_data(str(exc))}")
            return 1
    else:
        print(markdown)
    for line in annotations:
        print(line)
    total = len(result.get("errors") or [])
    if total > MAX_ANNOTATIONS:
        print(f"共 {total} 条错误, 仅输出前 {MAX_ANNOTATIONS} 条注解; 完整错误表见任务摘要。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
