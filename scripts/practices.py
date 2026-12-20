"""Shared names and path rules for practice documents and skill packaging."""

from __future__ import annotations

import re
from pathlib import Path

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


def is_agents_document(name: str) -> bool:
    """Return whether a filename is a main or language-variant practice document."""
    return name == AGENTS_FILENAME or AGENTS_VARIANT_PATTERN.fullmatch(name) is not None


def iter_leaf_dirs(src_root: Path) -> list[Path]:
    """Return directories at src/<primary>/<secondary>/<author> in lexical order."""
    if not src_root.is_dir():
        return []
    return sorted(
        path
        for path in src_root.rglob("*")
        if path.is_dir() and len(path.relative_to(src_root).parts) == LEAF_DEPTH
    )


def packaged_filename(leaf_rel: Path, source_name: str) -> str:
    """Build the md/ filename for a document kept below src/."""
    return "_".join((*leaf_rel.parts, source_name))
