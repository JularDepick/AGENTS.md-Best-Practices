#!/usr/bin/env python3
"""Render the skill index and, for package targets, rebuild md/ from src."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

try:
    import yaml
except ModuleNotFoundError:
    print(json.dumps({"ok": False, "target": None, "documents": 0, "copied_files": [], "skill_updated": False, "errors": [{"code": "missing_dependency", "path": "", "message": "需要安装 PyYAML, 请执行 python -m pip install -r scripts/requirements.txt"}]}, ensure_ascii=False, indent=2))
    raise SystemExit(2)

from practices import (
    AGENTS_FILENAME,
    INDEX_FILENAME,
    KEEP_FILENAME,
    MD_DIRNAME,
    SKILL_DIRNAME,
    SKILL_FILENAME,
    SKILL_INDEX_HEADING,
    SRC_DIRNAME,
    collision_key,
    document_language,
    is_agents_document,
    is_regular_file,
    iter_leaf_dirs,
    load_yaml_text,
    packaged_filename,
    segment_problem,
)

TABLE_HEADER = (
    "| 文档 | 一级分类 | 二级分类 | 作者 | 标签 | 简述 |",
    "|:---:|:---:|:---:|:---:|:---:|:---:|",
)


@dataclass(frozen=True)
class PracticeDocument:
    leaf_rel: Path
    source_name: str
    source_path: Path
    packaged_name: str
    title: str
    description: str
    tags: tuple[str, ...]


class BuildFailure(Exception):
    def __init__(self, code: str, message: str, path: str = "") -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.path = path


def relative_path(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def index_text(metadata: dict[Any, Any], key: str, path: str) -> str:
    value = metadata.get(key)
    if not isinstance(value, str) or not value.strip():
        raise BuildFailure("index_invalid_field", f"{key} 必须是非空字符串", path)
    if "\n" in value or "\r" in value:
        raise BuildFailure("index_invalid_field", f"{key} 必须是单行字符串", path)
    return value


def index_tags(metadata: dict[Any, Any], path: str) -> tuple[str, ...]:
    tags = metadata.get("tags")
    if tags is None:
        return ()
    if not isinstance(tags, list) or any(not isinstance(tag, str) or not tag.strip() or "\n" in tag or "\r" in tag for tag in tags):
        raise BuildFailure("index_invalid_tags", "tags 必须是单行非空字符串数组", path)
    if len(set(tags)) != len(tags):
        raise BuildFailure("index_duplicate_tag", "tags 中存在重复值", path)
    return tuple(tags)


def validate_source_tree(src_root: Path, root: Path) -> None:
    """Reject symlinks and non-portable directory names anywhere below src."""
    pending = [src_root]
    while pending:
        directory = pending.pop(0)
        for entry in sorted(directory.iterdir(), key=lambda item: item.name):
            rel = relative_path(entry, root)
            if entry.is_symlink():
                raise BuildFailure("symlink_not_allowed", "打包输入不允许符号链接", rel)
            if entry.is_dir():
                problem = segment_problem(entry.name)
                if problem:
                    raise BuildFailure("invalid_directory_name", problem, rel)
                pending.append(entry)


def collect_documents(root: Path) -> list[PracticeDocument]:
    src_root = root / SRC_DIRNAME
    if not src_root.is_dir() or src_root.is_symlink():
        raise BuildFailure("missing_src_directory", "缺少 src 目录", SRC_DIRNAME)
    validate_source_tree(src_root, root)
    leaves = iter_leaf_dirs(src_root)
    if not leaves:
        raise BuildFailure("no_practice_documents", "src 至少需要一个收录叶目录", SRC_DIRNAME)
    documents: list[PracticeDocument] = []
    owners: dict[str, Path] = {}
    for leaf_dir in leaves:
        leaf_rel = leaf_dir.relative_to(src_root)
        main_path = leaf_dir / AGENTS_FILENAME
        if main_path.is_symlink():
            raise BuildFailure("symlink_not_allowed", "打包输入不允许符号链接", relative_path(main_path, root))
        if not is_regular_file(main_path):
            raise BuildFailure("missing_agents_file", "叶目录缺少 AGENTS.md", relative_path(main_path, root))
        index_path = leaf_dir / INDEX_FILENAME
        if index_path.is_symlink():
            raise BuildFailure("symlink_not_allowed", "打包输入不允许符号链接", relative_path(index_path, root))
        if not is_regular_file(index_path):
            raise BuildFailure("missing_index_file", "叶目录缺少 index.yml", relative_path(index_path, root))
        index_rel = relative_path(index_path, root)
        try:
            metadata = load_yaml_text(index_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError) as exc:
            raise BuildFailure("index_unreadable", f"无法读取 index.yml: {exc}", index_rel) from exc
        except yaml.YAMLError as exc:
            raise BuildFailure("index_invalid_yaml", f"index.yml 不是合法 YAML: {exc}", index_rel) from exc
        if not isinstance(metadata, dict):
            raise BuildFailure("index_not_mapping", "index.yml 顶层必须是键值映射", index_rel)
        title = index_text(metadata, "title", index_rel)
        description = index_text(metadata, "description", index_rel)
        tags = index_tags(metadata, index_rel)
        sources: list[Path] = []
        for entry in sorted(leaf_dir.iterdir(), key=lambda item: item.name):
            if entry.is_symlink():
                if entry.name == INDEX_FILENAME or is_agents_document(entry.name):
                    raise BuildFailure("symlink_not_allowed", "打包输入不允许符号链接", relative_path(entry, root))
                continue
            if is_regular_file(entry) and is_agents_document(entry.name):
                sources.append(entry)
        sources.sort(key=lambda item: (item.name != AGENTS_FILENAME, item.name))
        for source in sources:
            packaged = packaged_filename(leaf_rel, source.name)
            key = collision_key(packaged)
            if key in owners:
                raise BuildFailure("package_name_collision", f"技能包文件名冲突 {packaged}: {relative_path(owners[key], root)} 与 {relative_path(source, root)}", relative_path(source, root))
            owners[key] = source
            documents.append(PracticeDocument(leaf_rel, source.name, source, packaged, title, description, tags))
    return documents


def escape_cell(value: str) -> str:
    return value.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def escape_link_label(value: str) -> str:
    return escape_cell(value).replace("[", "\\[").replace("]", "\\]")


def render_rows(documents: list[PracticeDocument], target: str) -> list[str]:
    rows: list[str] = []
    for document in documents:
        if target == "repo":
            href = "../src/" + quote(f"{document.leaf_rel.as_posix()}/{document.source_name}", safe="/")
        else:
            href = "./md/" + quote(document.packaged_name)
        language = document_language(document.source_name)
        label = document.title if language is None else f"{document.title} ({language})"
        tags_text = "、".join(document.tags)
        row = (
            f"| [{escape_link_label(label)}]({href}) "
            f"| {escape_cell(document.leaf_rel.parts[0])} | {escape_cell(document.leaf_rel.parts[1])} | {escape_cell(document.leaf_rel.parts[2])} "
            f"| {escape_cell(tags_text)} | {escape_cell(document.description)} |"
        )
        rows.append(row)
    return rows


def compose_skill_text(root: Path, rows: list[str]) -> tuple[Path, str, str]:
    skill_path = root / SKILL_DIRNAME / SKILL_FILENAME
    original = skill_path.read_text(encoding="utf-8")
    lines = original.splitlines()
    heading_index = next((index for index in range(len(lines) - 1, -1, -1) if lines[index].strip() == SKILL_INDEX_HEADING), None)
    if heading_index is None:
        raise BuildFailure("missing_index_heading", f"{SKILL_FILENAME} 缺少索引标题: {SKILL_INDEX_HEADING}", relative_path(skill_path, root))
    prefix = "\n".join(lines[: heading_index + 1]).rstrip()
    generated = ["", "", *TABLE_HEADER, *rows]
    return skill_path, original, prefix + "\n".join(generated) + "\n"


def replace_text_atomic(path: Path, text: str) -> None:
    handle_fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temp_path = Path(temp_name)
    try:
        with os.fdopen(handle_fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(temp_path, path)
    except BaseException:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def stage_md(skill_dir: Path, md_dir: Path, documents: list[PracticeDocument]) -> Path:
    staging = Path(tempfile.mkdtemp(prefix=".md-build-", dir=skill_dir))
    try:
        for document in documents:
            (staging / document.packaged_name).write_bytes(document.source_path.read_bytes())
        keep_path = md_dir / KEEP_FILENAME
        if is_regular_file(keep_path):
            shutil.copyfile(keep_path, staging / KEEP_FILENAME)
        else:
            (staging / KEEP_FILENAME).write_bytes(b"")
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return staging


def install_package(root: Path, skill_path: Path, original: str, updated: str, staging: Path) -> bool:
    skill_dir = root / SKILL_DIRNAME
    md_dir = skill_dir / MD_DIRNAME
    backup_parent: Path | None = None
    backup: Path | None = None
    old_moved = False
    new_installed = False
    try:
        if md_dir.exists() or md_dir.is_symlink():
            backup_parent = Path(tempfile.mkdtemp(prefix=".md-backup-", dir=skill_dir))
            backup = backup_parent / "md"
            os.replace(md_dir, backup)
            old_moved = True
        os.replace(staging, md_dir)
        new_installed = True
        if updated != original:
            replace_text_atomic(skill_path, updated)
    except BaseException:
        if new_installed and (md_dir.exists() or md_dir.is_symlink()):
            shutil.rmtree(md_dir, ignore_errors=True)
        if old_moved and backup is not None and (backup.exists() or backup.is_symlink()):
            os.replace(backup, md_dir)
        if backup_parent is not None:
            shutil.rmtree(backup_parent, ignore_errors=True)
        shutil.rmtree(staging, ignore_errors=True)
        raise
    if backup_parent is not None:
        shutil.rmtree(backup_parent, ignore_errors=True)
    return updated != original


def build(root: Path, target: str) -> dict[str, Any]:
    documents = collect_documents(root)
    rows = render_rows(documents, target)
    skill_path, original, updated = compose_skill_text(root, rows)
    if target == "repo":
        copied: list[str] = []
        changed = updated != original
        if changed:
            replace_text_atomic(skill_path, updated)
    else:
        skill_dir = root / SKILL_DIRNAME
        md_dir = skill_dir / MD_DIRNAME
        staging = stage_md(skill_dir, md_dir, documents)
        changed = install_package(root, skill_path, original, updated, staging)
        copied = [f"{SKILL_DIRNAME}/{MD_DIRNAME}/{document.packaged_name}" for document in documents]
    return {
        "ok": True,
        "target": target,
        "documents": len(documents),
        "copied_files": copied,
        "skill_updated": changed,
        "errors": [],
    }


def failure_payload(target: str, code: str, message: str, path: str) -> dict[str, Any]:
    return {
        "ok": False,
        "target": target,
        "documents": 0,
        "copied_files": [],
        "skill_updated": False,
        "errors": [{"code": code, "path": path, "message": message}],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="仓库根目录")
    parser.add_argument("--target", choices=("repo", "package"), default="package", help="repo: 索引链接 src 源文件; package: 生成 md 副本并链接包内副本")
    args = parser.parse_args()
    try:
        result = build(args.root.resolve(), args.target)
    except BuildFailure as exc:
        print(json.dumps(failure_payload(args.target, exc.code, exc.message, exc.path), ensure_ascii=False, indent=2))
        return 1
    except Exception as exc:
        print(json.dumps(failure_payload(args.target, "build_failed", f"{type(exc).__name__}: {exc}", ""), ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
