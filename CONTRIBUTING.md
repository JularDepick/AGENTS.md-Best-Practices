# Contributing to AGENTS.md-Best-Practices

[简体中文](./CONTRIBUTING_zh-CN.md) | English

Thank you for your interest in contributing. This collection improves through guidelines, corrections, translations, and workflow improvements from the community.

By participating, you agree to follow the [Code of Conduct](./CODE_OF_CONDUCT.md).

## Ways to Contribute

- Add a new guideline or improve an existing one.
- Fix documentation, links, or translations.
- Report bugs or suggest improvements through the issue templates.
- Improve validation, packaging, or GitHub Actions workflows.
- Review pull requests and share constructive feedback.

## Before You Start

- Search existing issues and pull requests to avoid duplicate work.
- For a new category or a larger change, open an issue first so the direction can be discussed.
- Keep each pull request focused on one topic.
- Only submit content you have the right to contribute under the project's license.

## Adding or Updating a Guideline

1. Create or update a leaf directory at `src/<primary-category>/<secondary-category>/<author>/`.
2. Add `AGENTS.md` with the guideline. Optional language versions use the exact filename pattern described in the src guide, for example `AGENTS_zh-CN.md`.
3. Add `index.yml` beside it. Every tag must come from the allowed vocabulary in [`src/tags.json`](./src/tags.json):

```yaml
title: Guideline title
description:
  - en-US: One-line summary used in the generated index
tags:
  - documentation
url: ./AGENTS.md
author: https://github.com/your-name
```

4. Read the [src guide](./src/README.md) for the full metadata, local tag vocabulary, naming, and directory constraints.
5. Run the local check from the repository root:

```text
python -m pip install -r scripts/requirements.txt
python scripts/check_src.py
```

A leaf directory must contain `index.yml`. When `url` is omitted or set to `./AGENTS.md`, it must also contain `AGENTS.md`. A remote http/https `url` names the main `AGENTS.md` source: the leaf may omit the local `AGENTS.md`, and packaging fetches the file into the package; when fetching fails, packaging falls back to a local `AGENTS.md` if present. PR validation checks URL syntax, host, port, and filename without fetching content. `description` is a list of locale mappings; each tag must belong to the allowed vocabulary in `src/tags.json`. Do not add symlinks or unrelated files to a leaf. Directory names must be portable; metadata must not contain unknown fields, duplicate YAML keys, or unquoted values that YAML interprets as booleans, numbers, dates, or null in text fields such as `title`, descriptions, tag items, or `url`. Optional `tags` and `author` may be omitted; explicit `null` is treated as absent for those optional fields. Incorrect leaf-level directory structure is skipped with warnings; invalid metadata or tags outside the vocabulary are errors.

## Reporting Issues

Use the [issue templates](https://github.com/JularDepick/AGENTS.md-Best-Practices/issues/new/choose). For bugs, include the command you ran, expected and actual results, your operating system, Python and PyYAML versions, and the JSON output when available. For a new guideline proposal, describe the target category and the problem the guideline solves.

## Proposing Code or Workflow Changes

CI uses Python 3.13. The validation command above is required before opening a pull request. To inspect the generated indexes locally:

```text
python scripts/build_skill.py --target repo
python scripts/build_skill.py --target package
```

The generated index in `SKILL.md` and files in `agents-md-best-practices/md/` are maintained by CI. Do not hand-edit the generated index section or commit `md/` copies. Running the build commands locally is only for verification; revert generated output before committing.

Pull requests run the `检查 src 收录变动` workflow. It validates the changed leaves, or the full collection when files under `scripts/`, `.github/workflows/`, `.github/scripts/`, or `src/tags.json` change, then writes a summary to the Actions job summary. Resolve every error before requesting review. A green check with warnings is not enough: structural warnings cause the affected leaf to be skipped, so review the summary and confirm `checked_leaves` includes your leaf and that no unexpected warnings remain.

## Pull Request Checklist

- [ ] I have read the Contributing Guide and the Code of Conduct.
- [ ] The change is focused on one topic and linked to an issue when applicable.
- [ ] `python scripts/check_src.py` passes locally.
- [ ] I reviewed warnings and confirmed my leaf is not skipped: `checked_leaves` includes it and no unexpected warnings remain.
- [ ] New or changed leaf directories contain `AGENTS.md` and `index.yml`, plus any intended language versions, without unrelated files or symlinks; every tag belongs to `src/tags.json`.
- [ ] No generated `md/` copies are committed and the generated index was not edited by hand.
- [ ] Documentation and both language versions are updated when behavior or usage changes.
- [ ] Unrelated formatting or refactoring is avoided.

## Review and License

Maintainers review pull requests and may request changes to keep the collection consistent. By contributing, you agree that your contributions are licensed under the [MIT + NO CLAUDE License (MITNC-1.0)](./LICENSE).
