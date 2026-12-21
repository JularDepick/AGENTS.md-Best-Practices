#!/usr/bin/env python3
"""Validate src layout and index.yml metadata, then print a JSON report."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

try:
    import yaml
except ModuleNotFoundError:
    print(json.dumps({"ok": False, "scope": None, "checked_leaves": [], "errors": [{"code": "missing_dependency", "path": "", "message": "需要安装 PyYAML, 请执行 python -m pip install -r scripts/requirements.txt"}]}, ensure_ascii=False, indent=2))
    raise SystemExit(2)

from practices import (
    AGENTS_FILENAME,
    INDEX_FILENAME,
    LEAF_DEPTH,
    README_FILENAME,
    SKILL_DIRNAME,
    SKILL_FILENAME,
    SKILL_INDEX_HEADING,
    SRC_DIRNAME,
    collision_key,
    is_agents_document,
    is_regular_file,
    iter_leaf_dirs,
    load_yaml_text,
    packaged_filename,
    segment_problem,
)

REQUIRED_INDEX_FIELDS = ("title", "description")
ALLOWED_INDEX_FIELDS = frozenset((*REQUIRED_INDEX_FIELDS, "tags"))
RULE_CHANGE_PREFIXES = ("scripts/", ".github/workflows/", ".github/scripts/")


def relative_path(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


class Errors:
    def __init__(self) -> None:
        self.items: list[dict[str, str]] = []

    def add(self, code: str, path: str, message: str) -> None:
        item = {"code": code, "path": path, "message": message}
        if item not in self.items:
            self.items.append(item)


def validate_path_segments(relative: str, root: Path, errors: Errors) -> None:
    parts = relative.split("/")
    last_directory = min(len(parts) - 1, LEAF_DEPTH)
    for index in range(1, last_directory + 1):
        problem = segment_problem(parts[index])
        if problem:
            errors.add("invalid_directory_name", "/".join(parts[: index + 1]), problem)


def validate_skill_document(root: Path, errors: Errors) -> None:
    skill_path = root / SKILL_DIRNAME / SKILL_FILENAME
    rel = relative_path(skill_path, root)
    try:
        text = skill_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        errors.add("missing_index_heading", rel, f"无法读取 {SKILL_FILENAME}: {exc}")
        return
    if not any(line.strip() == SKILL_INDEX_HEADING for line in text.splitlines()):
        errors.add("missing_index_heading", rel, f"{SKILL_FILENAME} 缺少索引标题: {SKILL_INDEX_HEADING}")


def validate_index(index_path: Path, root: Path, errors: Errors) -> None:
    rel = relative_path(index_path, root)
    try:
        data = load_yaml_text(index_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        errors.add("index_unreadable", rel, f"无法读取 index.yml: {exc}")
        return
    except yaml.YAMLError as exc:
        errors.add("index_invalid_yaml", rel, f"index.yml 不是合法 YAML: {exc}")
        return
    if not isinstance(data, dict):
        errors.add("index_not_mapping", rel, "index.yml 顶层必须是键值映射")
        return
    for key in data:
        if not isinstance(key, str):
            errors.add("index_invalid_key_type", rel, f"字段名必须是字符串: {key!r}")
        elif key not in ALLOWED_INDEX_FIELDS:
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
    if "tags" not in data or data["tags"] is None:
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
    validate_path_segments(leaf_rel, root, errors)
    for entry in sorted(leaf_dir.iterdir(), key=lambda item: item.name):
        if entry.is_symlink():
            errors.add("symlink_not_allowed", relative_path(entry, root), "src 内不允许符号链接")
        elif entry.is_dir():
            errors.add("unexpected_directory", relative_path(entry, root), "叶目录不能包含子目录")
        elif entry.name not in (AGENTS_FILENAME, INDEX_FILENAME) and not is_agents_document(entry.name):
            errors.add("unexpected_file", relative_path(entry, root), "叶目录只允许 AGENTS.md、可选的 AGENTS_<语言>.md 与 index.yml")
    agents_path = leaf_dir / AGENTS_FILENAME
    if not is_regular_file(agents_path):
        errors.add("missing_agents_file", relative_path(agents_path, root), "叶目录缺少 AGENTS.md")
    index_path = leaf_dir / INDEX_FILENAME
    if not is_regular_file(index_path):
        errors.add("missing_index_file", relative_path(index_path, root), "叶目录缺少 index.yml")
    else:
        validate_index(index_path, root, errors)


def validate_collisions(leaf_dirs: list[Path], root: Path, errors: Errors, leaf_filter: set[str] | None = None) -> None:
    src_root = root / SRC_DIRNAME
    owners: dict[str, list[Path]] = {}
    for leaf_dir in leaf_dirs:
        leaf_rel = leaf_dir.relative_to(src_root)
        for entry in sorted(leaf_dir.iterdir(), key=lambda item: item.name):
            if is_regular_file(entry) and is_agents_document(entry.name):
                owners.setdefault(collision_key(packaged_filename(leaf_rel, entry.name)), []).append(entry)
    for _, paths in sorted(owners.items()):
        if len(paths) < 2:
            continue
        if leaf_filter is not None and not any("/".join(path.relative_to(root).parts[:4]) in leaf_filter for path in paths):
            continue
        joined = ", ".join(relative_path(path, root) for path in paths)
        name = packaged_filename(paths[0].parent.relative_to(src_root), paths[0].name)
        for path in paths:
            errors.add("package_name_collision", relative_path(path, root), f"技能包文件名冲突 {name}: {joined}")


def validate_all(root: Path, errors: Errors, checked: set[str]) -> None:
    validate_skill_document(root, errors)
    src_root = root / SRC_DIRNAME
    if not src_root.is_dir() or src_root.is_symlink():
        errors.add("missing_src_directory", SRC_DIRNAME, "缺少 src 目录")
        return

    def walk(directory: Path, depth: int) -> None:
        for entry in sorted(directory.iterdir(), key=lambda item: item.name):
            rel = relative_path(entry, root)
            if entry.is_symlink():
                errors.add("symlink_not_allowed", rel, "src 内不允许符号链接")
                continue
            if entry.is_dir():
                validate_path_segments(rel, root, errors)
                if depth + 1 < LEAF_DEPTH:
                    walk(entry, depth + 1)
            elif depth < LEAF_DEPTH and entry.name != README_FILENAME:
                errors.add("unexpected_file", rel, "src 的非叶层级只允许目录和 README.md")

    walk(src_root, 0)
    leaf_dirs = iter_leaf_dirs(src_root)
    if not leaf_dirs:
        errors.add("no_practice_documents", SRC_DIRNAME, "src 至少需要一个收录叶目录")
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


def check_changed_symlinks(root: Path, src_changes: list[str], errors: Errors) -> None:
    reported: set[str] = set()
    for path in src_changes:
        cursor = root
        for part in path.split("/"):
            cursor = cursor / part
            if not cursor.is_symlink():
                continue
            rel = relative_path(cursor, root)
            if rel not in reported:
                errors.add("symlink_not_allowed", rel, "src 内不允许符号链接")
                reported.add(rel)
            break


def validate_changed(root: Path, base_ref: str, errors: Errors, checked: set[str]) -> bool:
    validate_skill_document(root, errors)
    try:
        entries = git_diff_entries(root, base_ref)
    except RuntimeError as exc:
        errors.add("git_diff_failed", "", str(exc))
        return False
    changed_paths: set[str] = set()
    for _, old_path, new_path in entries:
        changed_paths.update((old_path, new_path))
    if any(path.startswith(RULE_CHANGE_PREFIXES) for path in changed_paths):
        validate_all(root, errors, checked)
        return True
    src_changes = sorted(path for path in changed_paths if path == SRC_DIRNAME or path.startswith(f"{SRC_DIRNAME}/"))
    if not src_changes:
        return False
    src_root = root / SRC_DIRNAME
    if not src_root.is_dir() or src_root.is_symlink():
        errors.add("missing_src_directory", SRC_DIRNAME, "缺少 src 目录")
        return False
    check_changed_symlinks(root, src_changes, errors)
    for path in src_changes:
        target = root / path
        if target.exists() or target.is_symlink():
            validate_path_segments(path, root, errors)
    affected_leaves: set[str] = set()
    for path in src_changes:
        parts = path.split("/")
        if len(parts) >= LEAF_DEPTH + 2:
            affected_leaves.add("/".join(parts[: LEAF_DEPTH + 1]))
    leaf_dirs = iter_leaf_dirs(src_root)
    if not leaf_dirs:
        errors.add("no_practice_documents", SRC_DIRNAME, "src 至少需要一个收录叶目录")
    for leaf_rel in sorted(affected_leaves):
        leaf_dir = root / leaf_rel
        if leaf_dir.is_symlink():
            continue
        if leaf_dir.is_dir():
            validate_leaf(leaf_dir, root, errors, checked)
        elif leaf_dir.exists():
            errors.add("invalid_leaf_path", leaf_rel, "叶目录路径必须是目录")
    for path in src_changes:
        parts = path.split("/")
        target = root / path
        if len(parts) < LEAF_DEPTH + 2 and target.is_file() and not target.is_symlink() and target.name != README_FILENAME:
            errors.add("unexpected_file", path, "src 的非叶层级只允许目录和 README.md")
    validate_collisions(leaf_dirs, root, errors, leaf_filter=affected_leaves)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="仓库根目录")
    parser.add_argument("--base-ref", help="只检查此 Git 引用到 HEAD 的 src/ 变动, 使用三点差异")
    args = parser.parse_args()
    root = args.root.resolve()
    errors = Errors()
    checked: set[str] = set()
    full_check = False
    try:
        if args.base_ref:
            full_check = validate_changed(root, args.base_ref, errors, checked)
        else:
            validate_all(root, errors, checked)
    except Exception as exc:
        errors.add("check_failed", "", f"{type(exc).__name__}: {exc}")
    result: dict[str, Any] = {
        "ok": not errors.items,
        "scope": "changed" if args.base_ref else "all",
        "checked_leaves": sorted(checked),
        "errors": errors.items,
    }
    if args.base_ref:
        result["base_ref"] = args.base_ref
    if full_check:
        result["full_check"] = True
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
