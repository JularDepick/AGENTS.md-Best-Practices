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
    print(json.dumps({"ok": False, "scope": None, "checked_leaves": [], "errors": [{"code": "missing_dependency", "path": "", "message": "需要安装 PyYAML, 请执行 python -m pip install -r scripts/requirements.txt"}], "warnings": []}, ensure_ascii=False, indent=2))
    raise SystemExit(2)

from practices import (
    AGENTS_FILENAME,
    INDEX_FILENAME,
    LEAF_DEPTH,
    SKILL_DIRNAME,
    SKILL_FILENAME,
    SKILL_INDEX_HEADING,
    SRC_DIRNAME,
    TAGS_FILENAME,
    collision_key,
    discover_src,
    inspect_leaf_structure,
    is_regular_file,
    is_remote_url,
    load_git_symlink_paths,
    load_practice_metadata,
    load_tag_vocabulary,
    make_issue,
    packaged_filename,
)

RULE_CHANGE_PREFIXES = ("scripts/", ".github/workflows/", ".github/scripts/")


def relative_path(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


class Issues:
    def __init__(self) -> None:
        self.items: list[dict[str, str]] = []

    def add(self, code: str, path: str, message: str) -> None:
        item = make_issue(code, path, message)
        if item not in self.items:
            self.items.append(item)

    def extend(self, issues: list[dict[str, str]]) -> None:
        for item in issues:
            self.add(item["code"], item["path"], item["message"])


def validate_skill_document(root: Path, errors: Issues) -> None:
    skill_path = root / SKILL_DIRNAME / SKILL_FILENAME
    rel = relative_path(skill_path, root)
    try:
        text = skill_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        errors.add("missing_index_heading", rel, f"无法读取 {SKILL_FILENAME}: {exc}")
        return
    if not any(line.strip() == SKILL_INDEX_HEADING for line in text.splitlines()):
        errors.add("missing_index_heading", rel, f"{SKILL_FILENAME} 缺少索引标题: {SKILL_INDEX_HEADING}")


def validate_leaf(
    leaf_dir: Path,
    root: Path,
    errors: Issues,
    warnings: Issues,
    checked: set[str],
    allowed_tags: frozenset[str] | None = None,
    git_symlinks: set[str] | None = None,
) -> list[Path] | None:
    leaf_rel = relative_path(leaf_dir, root)
    checked.add(leaf_rel)
    documents, structural_issues = inspect_leaf_structure(leaf_dir, root, git_symlinks)
    if structural_issues:
        warnings.extend(structural_issues)
        return None
    index_rel = relative_path(leaf_dir / INDEX_FILENAME, root)
    metadata, metadata_issues = load_practice_metadata(leaf_dir / INDEX_FILENAME, index_rel)
    if metadata_issues:
        errors.extend(metadata_issues)
        return None
    assert metadata is not None
    main_path = leaf_dir / AGENTS_FILENAME
    if not is_regular_file(main_path) and not main_path.is_symlink():
        if is_remote_url(metadata.url):
            documents.append(main_path)
        else:
            warnings.add("missing_agents_file", relative_path(main_path, root), "叶目录缺少 AGENTS.md, 已跳过该叶目录")
            return None
    if allowed_tags is not None:
        unexpected_tags = [tag for tag in metadata.tags if tag not in allowed_tags]
        if unexpected_tags:
            errors.add("index_unexpected_tag", index_rel, f"tags 超出 src/tags.json 的允许集合: {', '.join(unexpected_tags)}")
    return documents


def collision_warnings(documents_by_leaf: dict[str, list[Path]], root: Path, warnings: Issues, affected: set[str] | None = None) -> None:
    owners: dict[str, tuple[str, str]] = {}
    for leaf_rel in sorted(documents_by_leaf):
        documents = documents_by_leaf[leaf_rel]
        pending: list[tuple[str, Path]] = []
        local_keys: set[str] = set()
        conflicts: list[tuple[str, Path, str]] = []
        for document in documents:
            packaged = packaged_filename(Path(leaf_rel), document.name)
            key = collision_key(packaged)
            if key in owners:
                conflicts.append((packaged, document, owners[key][0]))
            elif key in local_keys:
                conflicts.append((packaged, document, leaf_rel))
            else:
                local_keys.add(key)
                pending.append((key, document))
        if conflicts:
            involved = {leaf_rel, *(owner_leaf for _, _, owner_leaf in conflicts)}
            if affected is None or bool(involved & affected):
                for packaged, document, _owner_leaf in conflicts:
                    warnings.add("package_name_collision", relative_path(document, root), f"技能包文件名冲突 {packaged}, 已跳过该叶目录")
            continue
        for key, document in pending:
            owners[key] = (leaf_rel, relative_path(document, root))


def validate_all(root: Path, errors: Issues, warnings: Issues, checked: set[str]) -> None:
    validate_skill_document(root, errors)
    src_root = root / SRC_DIRNAME
    git_symlinks = load_git_symlink_paths(root)
    if not src_root.is_dir() or src_root.is_symlink() or SRC_DIRNAME in git_symlinks:
        errors.add("missing_src_directory", SRC_DIRNAME, "缺少 src 目录")
        return
    tags_rel = f"{SRC_DIRNAME}/{TAGS_FILENAME}"
    vocabulary, vocabulary_issues = load_tag_vocabulary(src_root / TAGS_FILENAME, tags_rel)
    if vocabulary_issues:
        errors.extend(vocabulary_issues)
    allowed_tags = vocabulary.allowed if vocabulary is not None else None
    leaves, discovery_issues = discover_src(src_root, root, git_symlinks)
    warnings.extend(discovery_issues)
    documents_by_leaf: dict[str, list[Path]] = {}
    for leaf_dir in leaves:
        documents = validate_leaf(leaf_dir, root, errors, warnings, checked, allowed_tags, git_symlinks)
        if documents is not None:
            documents_by_leaf[leaf_dir.relative_to(src_root).as_posix()] = documents
    collision_warnings(documents_by_leaf, root, warnings)
    if not documents_by_leaf:
        warnings.add("no_practice_documents", SRC_DIRNAME, "src 中没有可用的收录叶目录")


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


def is_related(path: str, changed_paths: set[str]) -> bool:
    for changed in changed_paths:
        if changed == path or changed.startswith(path + "/") or path.startswith(changed + "/"):
            return True
    return False


def validate_changed(root: Path, base_ref: str, errors: Issues, warnings: Issues, checked: set[str]) -> bool:
    validate_skill_document(root, errors)
    try:
        entries = git_diff_entries(root, base_ref)
    except RuntimeError as exc:
        errors.add("git_diff_failed", "", str(exc))
        return False
    changed_paths: set[str] = set()
    for _, old_path, new_path in entries:
        changed_paths.update((old_path, new_path))
    tags_rel = f"{SRC_DIRNAME}/{TAGS_FILENAME}"
    if any(path.startswith(RULE_CHANGE_PREFIXES) for path in changed_paths) or tags_rel in changed_paths:
        validate_all(root, errors, warnings, checked)
        return True
    src_changes = sorted(path for path in changed_paths if path == SRC_DIRNAME or path.startswith(f"{SRC_DIRNAME}/"))
    if not src_changes:
        return False
    src_root = root / SRC_DIRNAME
    git_symlinks = load_git_symlink_paths(root)
    if not src_root.is_dir() or src_root.is_symlink() or SRC_DIRNAME in git_symlinks:
        errors.add("missing_src_directory", SRC_DIRNAME, "缺少 src 目录")
        return False
    vocabulary, vocabulary_issues = load_tag_vocabulary(src_root / TAGS_FILENAME, tags_rel)
    if vocabulary_issues:
        errors.extend(vocabulary_issues)
    allowed_tags = vocabulary.allowed if vocabulary is not None else None
    leaves, discovery_issues = discover_src(src_root, root, git_symlinks)
    for issue in discovery_issues:
        if is_related(issue["path"], changed_paths):
            warnings.add(issue["code"], issue["path"], issue["message"])
    candidate_leaves = {leaf.relative_to(src_root).as_posix(): leaf for leaf in leaves}
    affected_leaves: set[str] = set()
    for path in src_changes:
        parts = path.split("/")
        if len(parts) >= LEAF_DEPTH + 2:
            affected_leaves.add("/".join(parts[1 : LEAF_DEPTH + 1]))
        elif len(parts) == LEAF_DEPTH + 1:
            target = root / path
            if target.is_dir() or target.is_symlink():
                affected_leaves.add("/".join(parts[1 : LEAF_DEPTH + 1]))
    documents_by_leaf: dict[str, list[Path]] = {}
    for leaf_rel_src in sorted(candidate_leaves):
        if leaf_rel_src in affected_leaves:
            continue
        candidate = candidate_leaves[leaf_rel_src]
        docs, structural_issues = inspect_leaf_structure(candidate, root, git_symlinks)
        if structural_issues:
            continue
        metadata, metadata_issues = load_practice_metadata(candidate / INDEX_FILENAME, relative_path(candidate / INDEX_FILENAME, root))
        if metadata_issues:
            continue
        assert metadata is not None
        main_path = candidate / AGENTS_FILENAME
        if not is_regular_file(main_path) and not main_path.is_symlink():
            if not is_remote_url(metadata.url):
                continue
            docs.append(main_path)
        documents_by_leaf[leaf_rel_src] = docs
    for leaf_rel in sorted(affected_leaves):
        leaf_rel_root = f"{SRC_DIRNAME}/{leaf_rel}"
        leaf_dir = root / leaf_rel_root
        if leaf_rel in candidate_leaves:
            documents = validate_leaf(leaf_dir, root, errors, warnings, checked, allowed_tags, git_symlinks)
            if documents is not None:
                documents_by_leaf[leaf_rel] = documents
        elif leaf_dir.is_symlink():
            continue
        elif leaf_dir.is_dir():
            warnings.add("unexpected_directory", leaf_rel_root, "src 的非叶层级不允许该目录结构, 已跳过")
        elif leaf_dir.exists():
            warnings.add("invalid_leaf_path", leaf_rel_root, "叶目录路径必须是目录, 已跳过")
    collision_warnings(documents_by_leaf, root, warnings, affected=affected_leaves)
    if not documents_by_leaf:
        warnings.add("no_practice_documents", SRC_DIRNAME, "src 中没有可用的收录叶目录")
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="仓库根目录")
    parser.add_argument("--base-ref", help="只检查此 Git 引用到 HEAD 的 src/ 变动, 使用三点差异")
    args = parser.parse_args()
    root = args.root.resolve()
    errors = Issues()
    warnings = Issues()
    checked: set[str] = set()
    full_check = False
    try:
        if args.base_ref:
            full_check = validate_changed(root, args.base_ref, errors, warnings, checked)
        else:
            validate_all(root, errors, warnings, checked)
    except Exception as exc:
        errors.add("check_failed", "", f"{type(exc).__name__}: {exc}")
    result: dict[str, Any] = {
        "ok": not errors.items,
        "scope": "changed" if args.base_ref else "all",
        "checked_leaves": sorted(checked),
        "errors": errors.items,
        "warnings": warnings.items,
    }
    if args.base_ref:
        result["base_ref"] = args.base_ref
    if full_check:
        result["full_check"] = True
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
