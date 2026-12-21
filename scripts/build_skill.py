#!/usr/bin/env python3
"""Render the skill index and, for package targets, rebuild md/ from src."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

try:
    import yaml
except ModuleNotFoundError:
    print(json.dumps({"ok": False, "target": None, "documents": 0, "copied_files": [], "skill_updated": False, "errors": [{"code": "missing_dependency", "path": "", "message": "需要安装 PyYAML, 请执行 python -m pip install -r scripts/requirements.txt"}], "warnings": []}, ensure_ascii=False, indent=2))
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
    TAGS_FILENAME,
    collision_key,
    discover_src,
    document_language,
    inspect_leaf_structure,
    is_regular_file,
    load_git_symlink_paths,
    load_practice_metadata,
    load_tag_vocabulary,
    make_issue,
    packaged_filename,
    is_remote_url,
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
    descriptions: tuple[tuple[str, str], ...]
    tags: tuple[str, ...]
    url: str
    author: str | None
    content: bytes | None = None


class BuildFailure(Exception):
    def __init__(self, code: str, message: str, path: str = "", warnings: list[dict[str, str]] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.path = path
        self.warnings = list(warnings or [])


def relative_path(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def fetch_remote_document(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "agents-md-best-practices-build"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read()
    if not data:
        raise ValueError("远程 AGENTS.md 响应内容为空")
    return data


def collect_documents(root: Path, fetch_remote: bool = False) -> tuple[list[PracticeDocument], list[dict[str, str]]]:
    src_root = root / SRC_DIRNAME
    git_symlinks = load_git_symlink_paths(root)
    if not src_root.is_dir() or src_root.is_symlink() or SRC_DIRNAME in git_symlinks:
        raise BuildFailure("missing_src_directory", "缺少 src 目录", SRC_DIRNAME)
    leaves, warnings = discover_src(src_root, root, git_symlinks)
    tags_rel = f"{SRC_DIRNAME}/{TAGS_FILENAME}"
    vocabulary, vocabulary_issues = load_tag_vocabulary(src_root / TAGS_FILENAME, tags_rel)
    if vocabulary_issues:
        for issue in vocabulary_issues:
            warnings.append(make_issue(issue["code"], issue["path"], f"{issue['message']}, 软校验跳过 tags 允许集合检查"))
    allowed_tags = vocabulary.allowed if vocabulary is not None else None
    documents: list[PracticeDocument] = []
    owners: dict[str, str] = {}
    for leaf_dir in leaves:
        leaf_rel = leaf_dir.relative_to(src_root)
        docs, structural_issues = inspect_leaf_structure(leaf_dir, root, git_symlinks)
        if structural_issues:
            warnings.extend(structural_issues)
            continue
        index_rel = relative_path(leaf_dir / INDEX_FILENAME, root)
        metadata, metadata_issues = load_practice_metadata(leaf_dir / INDEX_FILENAME, index_rel)
        if metadata_issues:
            for issue in metadata_issues:
                warnings.append(make_issue(issue["code"], issue["path"], f"{issue['message']}, 已跳过该叶目录"))
            continue
        assert metadata is not None
        if allowed_tags is not None:
            for tag in metadata.tags:
                if tag not in allowed_tags:
                    warnings.append(make_issue("index_unexpected_tag", index_rel, f"标签 {tag!r} 不在 src/tags.json 的允许集合中 (软校验仅警告)"))
        main_path = leaf_dir / AGENTS_FILENAME
        local_main_exists = is_regular_file(main_path)
        if not local_main_exists:
            if is_remote_url(metadata.url):
                docs.append(main_path)
            else:
                warnings.append(make_issue("missing_agents_file", relative_path(main_path, root), "叶目录缺少 AGENTS.md, 已跳过该叶目录"))
                continue
        remote_content: bytes | None = None
        if fetch_remote and is_remote_url(metadata.url):
            try:
                remote_content = fetch_remote_document(metadata.url)
            except Exception as exc:
                if local_main_exists:
                    warnings.append(make_issue("source_fetch_failed", index_rel, f"无法从 url 获取 AGENTS.md: {type(exc).__name__}: {exc}; 已回退到本地 AGENTS.md"))
                else:
                    warnings.append(make_issue("source_fetch_failed", index_rel, f"无法从 url 获取 AGENTS.md: {type(exc).__name__}: {exc}, 本地没有可回退的 AGENTS.md, 已跳过该叶目录"))
                    continue
        docs.sort(key=lambda item: (item.name != AGENTS_FILENAME, item.name))
        pending: list[tuple[Path, str, str, bytes | None]] = []
        collision = False
        local_keys: set[str] = set()
        for source in docs:
            packaged = packaged_filename(leaf_rel, source.name)
            key = collision_key(packaged)
            if key in owners or key in local_keys:
                warnings.append(make_issue("package_name_collision", relative_path(source, root), f"技能包文件名冲突 {packaged}, 已跳过该叶目录"))
                collision = True
                break
            local_keys.add(key)
            content = remote_content if source.name == AGENTS_FILENAME else None
            pending.append((source, packaged, key, content))
        if collision:
            continue
        for source, packaged, key, content in pending:
            owners[key] = relative_path(source, root)
            documents.append(PracticeDocument(leaf_rel, source.name, source, packaged, metadata.title, metadata.descriptions, metadata.tags, metadata.url, metadata.author, content=content))
    if not documents:
        warnings.append(make_issue("no_practice_documents", SRC_DIRNAME, "src 中没有可用的收录叶目录"))
    return documents, warnings


def escape_cell(value: str) -> str:
    return value.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def escape_link_label(value: str) -> str:
    return escape_cell(value).replace("[", "\\[").replace("]", "\\]")


def escape_plain_text(value: str) -> str:
    return escape_link_label(value).replace("<", "&lt;").replace(">", "&gt;")


def escape_link_destination(value: str) -> str:
    return value.replace(" ", "%20").replace("(", "%28").replace(")", "%29").replace("|", "%7C").replace("<", "%3C").replace(">", "%3E")


def is_http_url(value: str) -> bool:
    return value.lower().startswith(("http://", "https://"))


def format_descriptions(descriptions: tuple[tuple[str, str], ...]) -> str:
    parts: list[str] = []
    for locale, text in descriptions:
        parts.append(f"{locale}: {text}" if locale else text)
    return "<br>".join(parts)


def render_rows(documents: list[PracticeDocument], target: str) -> list[str]:
    rows: list[str] = []
    for document in documents:
        if target == "package":
            href = "./md/" + quote(document.packaged_name)
        elif is_http_url(document.url):
            href = escape_link_destination(document.url)
        else:
            href = "../src/" + quote(f"{document.leaf_rel.as_posix()}/{document.source_name}", safe="/")
        language = document_language(document.source_name)
        label = document.title if language is None else f"{document.title} ({language})"
        tags_text = "、".join(document.tags)
        author_name = document.leaf_rel.parts[2]
        if document.author:
            if is_http_url(document.author):
                author_cell = f"[{escape_link_label(author_name)}]({escape_link_destination(document.author)})"
            else:
                author_cell = f"{escape_cell(author_name)} ({escape_plain_text(document.author)})"
        else:
            author_cell = escape_cell(author_name)
        description_text = format_descriptions(document.descriptions)
        row = (
            f"| [{escape_link_label(label)}]({href}) "
            f"| {escape_cell(document.leaf_rel.parts[0])} | {escape_cell(document.leaf_rel.parts[1])} | {author_cell} "
            f"| {escape_cell(tags_text)} | {escape_cell(description_text)} |"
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
    original_mode = path.stat().st_mode & 0o7777 if path.exists() else 0o644
    handle_fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temp_path = Path(temp_name)
    try:
        with os.fdopen(handle_fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.chmod(temp_path, original_mode)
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
        original_mode = md_dir.stat().st_mode & 0o7777 if md_dir.exists() else 0o755
        os.chmod(staging, original_mode)
        for document in documents:
            content = document.content if document.content is not None else document.source_path.read_bytes()
            (staging / document.packaged_name).write_bytes(content)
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
    documents, warnings = collect_documents(root, fetch_remote=target == "package")
    try:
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
    except BuildFailure as exc:
        exc.warnings = warnings
        raise
    return {
        "ok": True,
        "target": target,
        "documents": len(documents),
        "copied_files": copied,
        "skill_updated": changed,
        "errors": [],
        "warnings": warnings,
    }


def failure_payload(target: str, code: str, message: str, path: str, warnings: list[dict[str, str]] | None = None) -> dict[str, Any]:
    return {
        "ok": False,
        "target": target,
        "documents": 0,
        "copied_files": [],
        "skill_updated": False,
        "errors": [{"code": code, "path": path, "message": message}],
        "warnings": list(warnings or []),
    }


def escape_annotation_data(value: str) -> str:
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def escape_annotation_property(value: str) -> str:
    return escape_annotation_data(value).replace(":", "%3A").replace(",", "%2C")


def emit_warnings(warnings: list[dict[str, str]]) -> None:
    for issue in warnings:
        code = str(issue.get("code", "warning"))
        properties = [f"title={escape_annotation_property('打包提示 ' + code)}"]
        path = issue.get("path")
        if path:
            properties.insert(0, f"file={escape_annotation_property(str(path))}")
        message = escape_annotation_data(str(issue.get("message", "")))
        print(f"::warning {','.join(properties)}::{message}", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="仓库根目录")
    parser.add_argument("--target", choices=("repo", "package"), default="package", help="repo: 索引链接 src 源文件; package: 生成 md 副本并链接包内副本")
    args = parser.parse_args()
    try:
        result = build(args.root.resolve(), args.target)
    except BuildFailure as exc:
        payload = failure_payload(args.target, exc.code, exc.message, exc.path, exc.warnings)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        emit_warnings(payload["warnings"])
        return 1
    except Exception as exc:
        print(json.dumps(failure_payload(args.target, "build_failed", f"{type(exc).__name__}: {exc}", ""), ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    emit_warnings(result.get("warnings") or [])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
