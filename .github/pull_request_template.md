## 变更概要 / Summary

<!-- 说明本次 PR 的净变更,并在适用时关联 Issue。 / Describe the net change and link an issue when applicable. -->

## 变更类型 / Type of Change

- [ ] 新增或更新收录 / New or updated guideline
- [ ] 文档或翻译 / Documentation or translation
- [ ] 脚本或工作流修复 / Script or workflow fix
- [ ] 新功能或优化 / Feature or improvement
- [ ] 其他 / Other

## 自检 / Checklist

- [ ] 我已阅读 [贡献指南](https://github.com/JularDepick/AGENTS.md-Best-Practices/blob/main/CONTRIBUTING_zh-CN.md) / [Contributing Guide](https://github.com/JularDepick/AGENTS.md-Best-Practices/blob/main/CONTRIBUTING.md) 与 [行为准则](https://github.com/JularDepick/AGENTS.md-Best-Practices/blob/main/CODE_OF_CONDUCT.md)。 / I have read the Contributing Guide and the Code of Conduct.
- [ ] 变更聚焦单一主题,并在适用时关联 Issue。 / The change is focused on one topic and linked to an issue when applicable.
- [ ] 已在仓库根目录运行 `python scripts/check_src.py`,校验通过。 / `python scripts/check_src.py` passes locally.
- [ ] 我已检查 warnings,确认本次叶目录未被跳过:`checked_leaves` 包含它,且没有预期外的 warning。 / I reviewed warnings and confirmed my leaf is not skipped: `checked_leaves` includes it and no unexpected warnings remain.
- [ ] 新增或修改的叶目录包含 `AGENTS.md` 与 `index.yml`,需要时附带语言版本,未放入无关文件或符号链接;所有 tag 均属于 `src/tags.json`。 / New or changed leaf directories contain `AGENTS.md` and `index.yml`, plus any intended language versions, without unrelated files or symlinks; every tag belongs to `src/tags.json`.
- [ ] 未提交生成的 `md/` 副本,也未手改 `SKILL.md` 的索引段落。 / No generated `md/` copies are committed and the generated index was not edited by hand.
- [ ] 行为或用法变化时,已同步更新相关文档的中英文版本。 / Documentation and both language versions are updated when behavior or usage changes.
- [ ] 未包含无关的格式调整或重构。 / Unrelated formatting or refactoring is avoided.
