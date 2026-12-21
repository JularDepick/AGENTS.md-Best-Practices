"""Shared names, path rules, and safe YAML loading for practice documents."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import yaml

SRC_DIRNAME = "src"
SKILL_DIRNAME = "agents-md-best-practices"
MD_DIRNAME = "md"
SKILL_FILENAME = "SKILL.md"
SKILL_INDEX_HEADING = "## 索引"
AGENTS_FILENAME = "AGENTS.md"
INDEX_FILENAME = "index.yml"
README_FILENAME = "README.md"
KEEP_FILENAME = ".gitkeep"
LEAF_DEPTH = 3
AGENTS_VARIANT_PATTERN = re.compile(r"^AGENTS_[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*\.md$")
WINDOWS_RESERVED_NAMES = frozenset(("CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))))


def is_agents_document(name: str) -> bool:
    """Return whether a filename is a main or language-variant practice document."""
    return name == AGENTS_FILENAME or AGENTS_VARIANT_PATTERN.fullmatch(name) is not None


def document_language(name: str) -> str | None:
    """Return the language tag of a variant filename, or None for the main file."""
    if name == AGENTS_FILENAME or AGENTS_VARIANT_PATTERN.fullmatch(name) is None:
        return None
    return name[len("AGENTS_") : -len(".md")]


def is_regular_file(path: Path) -> bool:
    return path.is_file() and not path.is_symlink()


def iter_leaf_dirs(src_root: Path) -> list[Path]:
    """Return real leaf directories in stable POSIX lexical order without following symlinks."""
    if not src_root.is_dir() or src_root.is_symlink():
        return []
    leaves: list[Path] = []

    def visit(directory: Path, depth: int) -> None:
        for entry in directory.iterdir():
            if entry.is_symlink() or not entry.is_dir():
                continue
            if depth == LEAF_DEPTH:
                leaves.append(entry)
            else:
                visit(entry, depth + 1)

    visit(src_root, 1)
    return sorted(leaves, key=lambda path: path.relative_to(src_root).as_posix())


def packaged_filename(leaf_rel: Path, source_name: str) -> str:
    """Build the md/ filename for a document kept below src/."""
    return "_".join((*leaf_rel.parts, source_name))


def collision_key(name: str) -> str:
    """Normalize filenames for case-insensitive and normalization-insensitive collision checks."""
    return unicodedata.normalize("NFC", name).casefold()


def segment_problem(name: str) -> str | None:
    """Return a reason when a directory name is unsafe for portable skill archives."""
    if not name or name in (".", ".."):
        return "目录名不能为空或为相对路径标记"
    if any(unicodedata.category(char) == "Cc" or char in '<>:"\\|?*/' for char in name):
        return "目录名包含控制字符或 Windows 非法字符"
    if name.endswith((" ", ".")):
        return "目录名不能以空格或点结尾"
    if name.split(".", 1)[0].upper() in WINDOWS_RESERVED_NAMES:
        return "目录名使用了 Windows 保留设备名"
    return None


class DuplicateKeyError(yaml.YAMLError):
    pass


class UniqueKeyLoader(yaml.SafeLoader):
    pass


def _construct_mapping(loader: yaml.SafeLoader, node: yaml.MappingNode, deep: bool = False) -> dict[object, object]:
    loader.flatten_mapping(node)
    mapping: dict[object, object] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            hash(key)
        except TypeError as exc:
            raise yaml.constructor.ConstructorError(None, None, "found unhashable key", key_node.start_mark) from exc
        if key in mapping:
            raise DuplicateKeyError(f"重复的字段: {key!r}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping)


def load_yaml_text(text: str) -> object:
    """Parse YAML with the safe loader and reject duplicate mapping keys."""
    return yaml.load(text, Loader=UniqueKeyLoader)
