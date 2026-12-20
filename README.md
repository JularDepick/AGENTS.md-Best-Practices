<div align="center">

# AGENTS.md-Best-Practices

[![Version](https://img.shields.io/badge/Version-0.3.0-green)](https://github.com/JularDepick/AGENTS.md-Best-Practices/releases/tag/v0.3.0)
[![Copyright](https://img.shields.io/badge/Copyright-JularDepick-0066AA)](./COPYRIGHT)
[![MIT](https://img.shields.io/badge/License-MIT-yellow)](./LICENSE)

[[English]](./README.md)
[[简体中文]](./README_zh-CN.md)

</div>

A collection of general prompt engineering best practices that follows the [AGENTS.md open specification](https://github.com/agentsmd/agents.md).

## Features

- Organizes entries by `primary category / secondary category / author`, with an `index.yml` beside every `AGENTS.md` for its title, description, and tags.
- Provides the [SKILL.md](./agents-md-best-practices/SKILL.md) skill entry point for selecting and loading documents by index.
- Validates `src/` structure and `index.yml` format on pull requests.
- Rebuilds skill payloads from `src/` and writes the `SKILL.md` index back on branch pushes; uploads the skill archive to Release assets.

## Quick Start

### As AGENTS.md

Choose an `AGENTS.md` using the [src collection guide](./src/README.md) (Chinese), download it to your project root, start your local Agent, and prompt it to load the file.

### As SKILL.md

Download `SKILL-agents-md-best-practices-<tag>.zip` from GitHub Releases, extract it, place the `agents-md-best-practices/` directory in your local Agent skill directory, start your local Agent, and prompt it to load the skill.

## Collection

See the [index section of SKILL.md](./agents-md-best-practices/SKILL.md#索引) for the complete list. CI generates that section from `src/`.

## Contributing

Contributions are welcome:

1. Submit an entry: add `AGENTS.md` and its adjacent `index.yml` following the [src collection guide](./src/README.md) (Chinese).
2. Report issues: open an Issue for bugs or improvements.
3. Improve documentation: refine existing documents or translations.
4. Develop features: implement new features or improve workflows.

Run `python scripts/check_src.py` from the repository root to check the collection locally. The script prints a JSON report.

## License

This project is licensed under the [MIT License](./LICENSE).

Copyright &copy; 2026 [JularDepick](https://github.com/JularDepick). See [COPYRIGHT](./COPYRIGHT) for details.
