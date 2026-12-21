"""Shared names, path rules, metadata parsing, and safe YAML loading."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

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
INDEX_REQUIRED_FIELDS = ("title", "description")
INDEX_ALLOWED_FIELDS = frozenset((*INDEX_REQUIRED_FIELDS, "tags", "url", "author"))


def make_issue(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "path": path, "message": message}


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


def discover_src(src_root: Path, root: Path) -> tuple[list[Path], list[dict[str, str]]]:
    """Return leaf candidates at the expected depth and warnings for skipped structure."""
    leaves: list[Path] = []
    issues: list[dict[str, str]] = []

    def rel(path: Path) -> str:
        return path.relative_to(root).as_posix()

    def walk(directory: Path, depth: int) -> None:
        for entry in sorted(directory.iterdir(), key=lambda item: item.name):
            entry_rel = rel(entry)
            if entry.is_symlink():
                issues.append(make_issue("symlink_not_allowed", entry_rel, "src 内不允许符号链接, 已跳过"))
                continue
            if entry.is_dir():
                problem = segment_problem(entry.name)
                if problem:
                    issues.append(make_issue("invalid_directory_name", entry_rel, f"{problem}, 已跳过"))
                    continue
                if depth + 1 == LEAF_DEPTH:
                    leaves.append(entry)
                elif depth + 1 < LEAF_DEPTH:
                    walk(entry, depth + 1)
            elif depth < LEAF_DEPTH and entry.name != README_FILENAME:
                issues.append(make_issue("unexpected_file", entry_rel, "src 的非叶层级只允许目录和 README.md, 已跳过"))
            elif depth < LEAF_DEPTH:
                continue
            else:
                issues.append(make_issue("unexpected_entry", entry_rel, "不支持的条目类型, 已跳过"))

    walk(src_root, 0)
    return sorted(leaves, key=lambda path: path.relative_to(src_root).as_posix()), issues


def inspect_leaf_structure(leaf_dir: Path, root: Path) -> tuple[list[Path], list[dict[str, str]]]:
    """Return document files and structural warnings for one leaf candidate."""
    documents: list[Path] = []
    issues: list[dict[str, str]] = []
    for entry in sorted(leaf_dir.iterdir(), key=lambda item: item.name):
        entry_rel = entry.relative_to(root).as_posix()
        if entry.is_symlink():
            issues.append(make_issue("symlink_not_allowed", entry_rel, "src 内不允许符号链接, 已跳过该叶目录"))
        elif entry.is_dir():
            issues.append(make_issue("unexpected_directory", entry_rel, "叶目录不能包含子目录, 已跳过该叶目录"))
        elif entry.name not in (AGENTS_FILENAME, INDEX_FILENAME) and not is_agents_document(entry.name):
            issues.append(make_issue("unexpected_file", entry_rel, "叶目录只允许 AGENTS.md、可选的 AGENTS_<语言>.md 与 index.yml, 已跳过该叶目录"))
        elif is_agents_document(entry.name):
            documents.append(entry)
    main_path = leaf_dir / AGENTS_FILENAME
    if not is_regular_file(main_path) and not main_path.is_symlink():
        issues.append(make_issue("missing_agents_file", main_path.relative_to(root).as_posix(), "叶目录缺少 AGENTS.md, 已跳过该叶目录"))
    index_path = leaf_dir / INDEX_FILENAME
    if not is_regular_file(index_path) and not index_path.is_symlink():
        issues.append(make_issue("missing_index_file", index_path.relative_to(root).as_posix(), "叶目录缺少 index.yml, 已跳过该叶目录"))
    return documents, issues


def index_url_problem(value: str) -> str | None:
    """Validate the url field: local ./AGENTS.md or an http(s) URL whose filename is AGENTS.md."""
    if value == "./AGENTS.md":
        return None
    if value != value.strip() or any(char.isspace() or unicodedata.category(char) == "Cc" for char in value):
        return "url 仅允许 ./AGENTS.md 或 http/https 协议的 URL, 且不能包含空白或控制字符"
    try:
        parts = urlsplit(value)
        hostname = parts.hostname
        _ = parts.port
    except ValueError:
        return "url 格式无效"
    if parts.scheme.lower() not in ("http", "https") or not hostname:
        return "url 仅允许 ./AGENTS.md 或带有效主机的 http/https 协议 URL"
    if parts.path.rsplit("/", 1)[-1] != "AGENTS.md":
        return "url 指向的文件名必须是 AGENTS.md"
    return None


@dataclass(frozen=True)
class PracticeMetadata:
    title: str
    descriptions: tuple[tuple[str, str], ...]
    tags: tuple[str, ...]
    url: str
    author: str | None


def _text_problem(value: object) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return "必须是非空字符串"
    if "\n" in value or "\r" in value:
        return "必须是单行字符串"
    return None


def load_practice_metadata(index_path: Path, rel: str) -> tuple[PracticeMetadata | None, list[dict[str, str]]]:
    """Parse and validate one index.yml, returning normalized metadata or errors."""
    issues: list[dict[str, str]] = []
    try:
        data = load_yaml_text(index_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        return None, [make_issue("index_unreadable", rel, f"无法读取 index.yml: {exc}")]
    except yaml.YAMLError as exc:
        return None, [make_issue("index_invalid_yaml", rel, f"index.yml 不是合法 YAML: {exc}")]
    if not isinstance(data, dict):
        return None, [make_issue("index_not_mapping", rel, "index.yml 顶层必须是键值映射")]
    for key in data:
        if not isinstance(key, str):
            issues.append(make_issue("index_invalid_key_type", rel, f"字段名必须是字符串: {key!r}"))
    for key in sorted(key for key in data if isinstance(key, str) and key not in INDEX_ALLOWED_FIELDS):
        issues.append(make_issue("index_unknown_field", rel, f"不允许的字段: {key}"))

    title = data.get("title")
    if "title" not in data:
        issues.append(make_issue("index_missing_field", rel, "缺少必填字段: title"))
    else:
        problem = _text_problem(title)
        if problem:
            issues.append(make_issue("index_invalid_field", rel, f"title {problem}"))

    descriptions: list[tuple[str, str]] = []
    if "description" not in data:
        issues.append(make_issue("index_missing_field", rel, "缺少必填字段: description"))
    else:
        raw_description = data["description"]
        if isinstance(raw_description, str):
            problem = _text_problem(raw_description)
            if problem:
                issues.append(make_issue("index_invalid_field", rel, f"description {problem}"))
            else:
                descriptions.append(("", raw_description))
        elif isinstance(raw_description, list):
            if not raw_description:
                issues.append(make_issue("index_invalid_description", rel, "description 必须是非空的语言简介数组"))
            seen_locales: set[str] = set()
            for index, item in enumerate(raw_description):
                if not isinstance(item, dict) or not item:
                    issues.append(make_issue("index_invalid_description", rel, f"description[{index}] 必须是语言到简介的映射"))
                    continue
                for locale, text in item.items():
                    if not isinstance(locale, str) or not locale.strip() or "\n" in locale or "\r" in locale:
                        issues.append(make_issue("index_invalid_description", rel, f"description[{index}] 的语言标记必须是非空单行字符串"))
                        continue
                    if locale in seen_locales:
                        issues.append(make_issue("index_duplicate_description_locale", rel, f"description 中语言标记重复: {locale}"))
                        continue
                    problem = _text_problem(text)
                    if problem:
                        issues.append(make_issue("index_invalid_description", rel, f"description[{index}].{locale} {problem}"))
                        continue
                    seen_locales.add(locale)
                    descriptions.append((locale, text))
        else:
            issues.append(make_issue("index_invalid_description", rel, "description 必须是字符串或语言简介数组"))

    tags: list[str] = []
    if "tags" in data and data["tags"] is not None:
        raw_tags = data["tags"]
        if not isinstance(raw_tags, list):
            issues.append(make_issue("index_invalid_tags", rel, "tags 必须是字符串数组"))
        else:
            seen_tags: set[str] = set()
            for index, tag in enumerate(raw_tags):
                problem = _text_problem(tag)
                if problem:
                    issues.append(make_issue("index_invalid_tag", rel, f"tags[{index}] {problem}"))
                elif tag in seen_tags:
                    issues.append(make_issue("index_duplicate_tag", rel, f"tags 中存在重复值: {tag}"))
                else:
                    seen_tags.add(tag)
                    tags.append(tag)

    if "url" not in data:
        url = "./AGENTS.md"
    else:
        url = data["url"]
        if not isinstance(url, str) or not url.strip():
            issues.append(make_issue("index_invalid_url", rel, "url 必须是非空字符串"))
        else:
            problem = index_url_problem(url)
            if problem:
                issues.append(make_issue("index_invalid_url", rel, problem))

    author: str | None = None
    if "author" in data and data["author"] is not None:
        raw_author = data["author"]
        problem = _text_problem(raw_author)
        if problem:
            issues.append(make_issue("index_invalid_author", rel, f"author {problem}"))
        else:
            author = raw_author

    if issues:
        return None, issues
    return PracticeMetadata(title=title, descriptions=tuple(descriptions), tags=tuple(tags), url=url, author=author), []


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
