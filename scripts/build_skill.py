#!/usr/bin/env python3
"""Construct the skill package payload from src and regenerate the SKILL.md index."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote

from practices import (
    AGENTS_FILENAME,
    INDEX_FILENAME,
    KEEP_FILENAME,
    MD_DIRNAME,
    SKILL_DIRNAME,
    SKILL_FILENAME,
    SKILL_INDEX_HEADING,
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
    print(json.dumps({"ok": False, "error": "需要安装 PyYAML, 请执行 python -m pip install -r scripts/requirements.txt"}, ensure_ascii=False, indent=2))
    raise SystemExit(2)

TABLE_HEADER = (
    "| 文档 | 一级分类 | 二级分类 | 作者 | 标签 | 简述 |",
    "|:---:|:---:|:---:|:---:|:---:|:---:|",
)


def clear_generated_md(md_dir: Path) -> None:
    md_dir.mkdir(parents=True, exist_ok=True)
    for entry in md_dir.iterdir():
        if entry.name == KEEP_FILENAME:
            continue
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry)
        else:
            entry.unlink()


def escape_cell(value: str) -> str:
    return value.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def escape_link_label(value: str) -> str:
    return escape_cell(value).replace("[", "\\[").replace("]", "\\]")


def render_index_rows(root: Path, md_dir: Path) -> tuple[list[str], list[str]]:
    src_root = root / SRC_DIRNAME
    rows: list[str] = []
    copied: list[str] = []
    for leaf_dir in iter_leaf_dirs(src_root):
        leaf_rel = leaf_dir.relative_to(src_root)
        documents = sorted(
            (entry for entry in leaf_dir.iterdir() if entry.is_file() and is_agents_document(entry.name)),
            key=lambda item: item.name,
        )
        for document in documents:
            target = md_dir / packaged_filename(leaf_rel, document.name)
            target.write_bytes(document.read_bytes())
            copied.append(target.relative_to(root).as_posix())
        index_path = leaf_dir / INDEX_FILENAME
        metadata = yaml.safe_load(index_path.read_text(encoding="utf-8"))
        main_target = packaged_filename(leaf_rel, AGENTS_FILENAME)
        primary, secondary, author = leaf_rel.parts
        tags = metadata.get("tags") or []
        tags_text = "、".join(tags)
        row = (
            f"| [{escape_link_label(metadata['title'])}](./md/{quote(main_target)}) "
            f"| {escape_cell(primary)} | {escape_cell(secondary)} | {escape_cell(author)} "
            f"| {escape_cell(tags_text)} | {escape_cell(metadata['description'])} |"
        )
        rows.append(row)
    return rows, sorted(copied)


def write_skill_index(root: Path, rows: list[str]) -> bool:
    skill_path = root / SKILL_DIRNAME / SKILL_FILENAME
    original = skill_path.read_text(encoding="utf-8")
    lines = original.splitlines()
    heading_index = next((index for index in range(len(lines) - 1, -1, -1) if lines[index].strip() == SKILL_INDEX_HEADING), None)
    if heading_index is None:
        raise ValueError(f"{SKILL_FILENAME} 缺少索引标题: {SKILL_INDEX_HEADING}")
    prefix = "\n".join(lines[: heading_index + 1]).rstrip()
    generated = ["", "", *TABLE_HEADER, *rows]
    updated = prefix + "\n".join(generated) + "\n"
    if updated == original:
        return False
    skill_path.write_text(updated, encoding="utf-8", newline="\n")
    return True


def build(root: Path) -> dict[str, Any]:
    md_dir = root / SKILL_DIRNAME / MD_DIRNAME
    clear_generated_md(md_dir)
    rows, copied = render_index_rows(root, md_dir)
    changed = write_skill_index(root, rows)
    return {
        "ok": True,
        "documents": len(rows),
        "copied_files": copied,
        "skill_updated": changed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="仓库根目录")
    args = parser.parse_args()
    result = build(args.root.resolve())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
