#!/usr/bin/env python3
"""Validate src structure and index.yml metadata, then print a JSON report."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from practices import (
    AGENTS_FILENAME,
    INDEX_FILENAME,
    LEAF_DEPTH,
    README_FILENAME,
    SRC_DIRNAME,
    is_agents_document,
    iter_leaf_dirs,
    packaged_filename,
)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

try:
    import yaml
except ModuleNotFoundError:
    print(json.dumps({"ok": False, "errors": [{"code": "missing_dependency", "path": "", "message": "需要安装 PyYAML, 请执行 python -m pip install -r scripts/requirements.txt"}]}, ensure_ascii=False, indent=2))
    raise SystemExit(2)

REQUIRED_INDEX_FIELDS = ("title", "description")
ALLOWED_INDEX_FIELDS = frozenset((*REQUIRED_INDEX_FIELDS, "tags"))


def relative_path(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


class Errors:
    def __init__(self) -> None:
        self.items: list[dict[str, str]] = []

    def add(self, code: str, path: str, message: str) -> None:
        item = {"code": code, "path": path, "message": message}
        if item not in self.items:
            self.items.append(item)


def validate_index(index_path: Path, root: Path, errors: Errors) -> None:
    rel = relative_path(index_path, root)
    try:
        data = yaml.safe_load(index_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        errors.add("index_unreadable", rel, f"无法读取 index.yml: {exc}")
        return
    except yaml.YAMLError as exc:
        errors.add("index_invalid_yaml", rel, f"index.yml 不是合法 YAML: {exc}")
        return
    if not isinstance(data, dict):
        errors.add("index_not_mapping", rel, "index.yml 顶层必须是键值映射")
        return
    for key in sorted(set(data) - ALLOWED_INDEX_FIELDS):
        errors.add("index_unknown_field", rel, f"不允许的字段: {key}")
    for key in REQUIRED_INDEX_FIELDS:
        if key not in data:
            errors.add("index_missing_field", rel, f"缺少必填字段: {key}")
            continue
        value = data[key]
        if not isinstance(value, str) or not value.strip():
            errors.add("index_invalid_field", rel, f"{key} 必须是非空字符串")
        elif "\n" in value or "\r" in value:
            errors.add("index_invalid_field", rel, f"{key} 必须是单行字符串")
    if "tags" not in data:
        return
    tags = data["tags"]
    if not isinstance(tags, list):
        errors.add("index_invalid_tags", rel, "tags 必须是字符串数组")
        return
    seen: set[str] = set()
    for index, tag in enumerate(tags):
        if not isinstance(tag, str) or not tag.strip():
            errors.add("index_invalid_tag", rel, f"tags[{index}] 必须是非空字符串")
        elif "\n" in tag or "\r" in tag:
            errors.add("index_invalid_tag", rel, f"tags[{index}] 必须是单行字符串")
        elif tag in seen:
            errors.add("index_duplicate_tag", rel, f"tags 中存在重复值: {tag}")
        else:
            seen.add(tag)


def validate_leaf(leaf_dir: Path, root: Path, errors: Errors, checked: set[str]) -> None:
    leaf_rel = relative_path(leaf_dir, root)
    checked.add(leaf_rel)
    for entry in sorted(leaf_dir.iterdir(), key=lambda item: item.name):
        if entry.is_dir():
            errors.add("unexpected_directory", relative_path(entry, root), "叶目录不能包含子目录")
        elif entry.name not in (AGENTS_FILENAME, INDEX_FILENAME) and not is_agents_document(entry.name):
            errors.add("unexpected_file", relative_path(entry, root), "叶目录只允许 AGENTS.md、可选的 AGENTS_<语言>.md 与 index.yml")
    agents_path = leaf_dir / AGENTS_FILENAME
    if not agents_path.is_file():
        errors.add("missing_agents_file", relative_path(agents_path, root), "叶目录缺少 AGENTS.md")
    index_path = leaf_dir / INDEX_FILENAME
    if not index_path.is_file():
        errors.add("missing_index_file", relative_path(index_path, root), "叶目录缺少 index.yml")
    else:
        validate_index(index_path, root, errors)


def validate_collisions(leaf_dirs: list[Path], root: Path, errors: Errors, leaf_filter: set[str] | None = None) -> None:
    src_root = root / SRC_DIRNAME
    owners: dict[str, list[Path]] = {}
    for leaf_dir in leaf_dirs:
        leaf_rel = leaf_dir.relative_to(src_root)
        for entry in sorted(leaf_dir.iterdir(), key=lambda item: item.name):
            if entry.is_file() and is_agents_document(entry.name):
                name = packaged_filename(leaf_rel, entry.name)
                owners.setdefault(name, []).append(entry)
    for name, paths in sorted(owners.items()):
        if len(paths) < 2:
            continue
        if leaf_filter is not None and not any("/".join(path.relative_to(root).parts[:4]) in leaf_filter for path in paths):
            continue
        joined = ", ".join(relative_path(path, root) for path in paths)
        for path in paths:
            errors.add("package_name_collision", relative_path(path, root), f"技能包文件名冲突 {name}: {joined}")


def validate_all(root: Path, errors: Errors, checked: set[str]) -> None:
    src_root = root / SRC_DIRNAME
    if not src_root.is_dir():
        errors.add("missing_src_directory", SRC_DIRNAME, "缺少 src 目录")
        return

    def walk(directory: Path, depth: int) -> None:
        for entry in sorted(directory.iterdir(), key=lambda item: item.name):
            if entry.is_dir():
                if depth + 1 < LEAF_DEPTH:
                    walk(entry, depth + 1)
            elif depth < LEAF_DEPTH and entry.name != README_FILENAME:
                errors.add("unexpected_file", relative_path(entry, root), "src 的非叶层级只允许目录和 README.md")

    walk(src_root, 0)
    leaf_dirs = iter_leaf_dirs(src_root)
    for leaf_dir in leaf_dirs:
        validate_leaf(leaf_dir, root, errors, checked)
    validate_collisions(leaf_dirs, root, errors)


def git_diff_entries(root: Path, base_ref: str) -> list[tuple[str, str, str]]:
    command = ["git", "-C", str(root), "diff", "--name-status", "-z", "--find-renames", f"{base_ref}...HEAD"]
    try:
        completed = subprocess.run(command, check=False, capture_output=True)
    except OSError as exc:
        raise RuntimeError(f"无法执行 git: {exc}") from exc
    if completed.returncode != 0:
        message = completed.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"git diff 失败: {message}")
    tokens = completed.stdout.decode("utf-8").split("\0")
    entries: list[tuple[str, str, str]] = []
    index = 0
    while index < len(tokens) and tokens[index]:
        status = tokens[index]
        index += 1
        if status[:1] in ("R", "C"):
            old_path, new_path = tokens[index], tokens[index + 1]
            index += 2
        else:
            old_path = new_path = tokens[index]
            index += 1
        entries.append((status, old_path, new_path))
    return entries


def validate_changed(root: Path, base_ref: str, errors: Errors, checked: set[str]) -> None:
    try:
        entries = git_diff_entries(root, base_ref)
    except RuntimeError as exc:
        errors.add("git_diff_failed", "", str(exc))
        return
    changed_paths: set[str] = set()
    for _, old_path, new_path in entries:
        changed_paths.update((old_path, new_path))
    src_changes = sorted(path for path in changed_paths if path == SRC_DIRNAME or path.startswith(f"{SRC_DIRNAME}/"))
    if not src_changes:
        return
    if not (root / SRC_DIRNAME).is_dir():
        errors.add("missing_src_directory", SRC_DIRNAME, "缺少 src 目录")
        return
    affected_leaves: set[str] = set()
    for path in src_changes:
        parts = path.split("/")
        if len(parts) >= LEAF_DEPTH + 2:
            affected_leaves.add("/".join(parts[: LEAF_DEPTH + 1]))
    leaf_dirs = iter_leaf_dirs(root / SRC_DIRNAME)
    for leaf_rel in sorted(affected_leaves):
        leaf_dir = root / leaf_rel
        if leaf_dir.is_dir():
            validate_leaf(leaf_dir, root, errors, checked)
        elif leaf_dir.exists():
            errors.add("invalid_leaf_path", leaf_rel, "叶目录路径必须是目录")
    for path in src_changes:
        parts = path.split("/")
        target = root / path
        if len(parts) < LEAF_DEPTH + 2 and target.is_file() and target.name != README_FILENAME:
            errors.add("unexpected_file", path, "src 的非叶层级只允许目录和 README.md")
    validate_collisions(leaf_dirs, root, errors, leaf_filter=affected_leaves)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="仓库根目录")
    parser.add_argument("--base-ref", help="只检查此 Git 引用到 HEAD 的 src/ 变动, 使用三点差异")
    args = parser.parse_args()
    root = args.root.resolve()
    errors = Errors()
    checked: set[str] = set()
    if args.base_ref:
        validate_changed(root, args.base_ref, errors, checked)
    else:
        validate_all(root, errors, checked)
    result: dict[str, Any] = {
        "ok": not errors.items,
        "scope": "changed" if args.base_ref else "all",
        "checked_leaves": sorted(checked),
        "errors": errors.items,
    }
    if args.base_ref:
        result["base_ref"] = args.base_ref
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
