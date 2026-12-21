<div align="center">

# AGENTS.md-Best-Practices

[![Version](https://img.shields.io/badge/Version-0.4.0-green)](https://github.com/JularDepick/AGENTS.md-Best-Practices/releases/tag/v0.4.0)
[![Copyright](https://img.shields.io/badge/Copyright-JularDepick-0066AA)](./COPYRIGHT)
[![MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-orange)](./LICENSE)

[[English]](./README.md)
[[简体中文]](./README_zh-CN.md)

</div>

A collection of general prompt engineering best practices that follows the [AGENTS.md open specification](https://github.com/agentsmd/agents.md).

## Features

- Organizes entries by `primary category / secondary category / author`, with an `index.yml` beside every `AGENTS.md` for its title, localized descriptions, tags, source URL, and author.
- Provides the [SKILL.md](./agents-md-best-practices/SKILL.md) skill entry point; the index lists the main file and optional language variants. Local `./AGENTS.md` entries link to `src/` in the repository view and to `md/` copies inside the skill package. Remote `url` entries link to their source URL in the repository view; packaging fetches the `AGENTS.md` content and ships it as an `md/` copy, falling back to a local `AGENTS.md` when the fetch fails.
- Validates `src/` structure, `index.yml` metadata, and tags against `src/tags.json` on pull requests: leaf-level structural issues are skipped with warnings, while invalid metadata or tags fail the check. Runs full validation when files under `scripts/`, `.github/workflows/`, `.github/scripts/`, or `src/tags.json` change.
- Rebuilds skill payloads from `src/` and writes the repository-view `SKILL.md` index back on branch pushes; uploads the skill archive to Release assets.

## Quick Start

### As AGENTS.md

Choose an `AGENTS.md` from the [SKILL.md index](./agents-md-best-practices/SKILL.md#索引), download it to your project root, start your local Agent, and prompt it to load the file.

### As SKILL.md

Download `SKILL-agents-md-best-practices-<tag>.zip` from GitHub Releases, extract it, place the `agents-md-best-practices/` directory in your local Agent skill directory, start your local Agent, and prompt it to load the skill.

## Collection

See the [index section of SKILL.md](./agents-md-best-practices/SKILL.md#索引) for the complete list. CI generates that section from `src/`: local `./AGENTS.md` entries point to `src/` in the repository view, while remote `url` entries link to their source URL there. Inside the skill archive, both kinds of entries point to packaged `md/` copies; for remote entries, packaging fetches the `AGENTS.md` content from `url`, falling back to a local copy when the fetch fails.

## Contributing

Contributions are welcome! Read the [Contributing Guide](./CONTRIBUTING.md) and the [Code of Conduct](./CODE_OF_CONDUCT.md) before you start.

You can submit guidelines, report issues, improve documentation or translations, or work on validation, packaging, and workflows. For a new guideline, prepare an adjacent `index.yml` as described in the [src collection guide](./src/README.md) (Chinese).

Install dependencies and check the collection locally from the repository root. The script prints a JSON report:

```text
python -m pip install -r scripts/requirements.txt
python scripts/check_src.py
```

## License

This project is licensed under the [MIT + NO CLAUDE License (MITNC-1.0)](./LICENSE).

Copyright &copy; 2026 [JularDepick](https://github.com/JularDepick). See [COPYRIGHT](./COPYRIGHT) for details.
