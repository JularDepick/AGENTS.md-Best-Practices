# 为 AGENTS.md-Best-Practices 贡献

[English](./CONTRIBUTING.md) | 简体中文

感谢你关注并参与本项目。社区的收录、更正、翻译与工作流改进让这份合集不断完善。

参与本项目即表示你同意遵守 [贡献者行为准则](./CODE_OF_CONDUCT.md)。

## 贡献方式

- 新增一篇收录,或改进已有收录。
- 修正文档、链接或翻译。
- 通过 Issue 表单报告问题或提出改进建议。
- 改进校验、打包或 GitHub Actions 工作流。
- 审阅 Pull Request 并提供建设性反馈。

## 开始之前

- 先搜索已有 Issue 与 Pull Request,避免重复工作。
- 新增分类或进行较大改动前,先开 Issue 讨论方向。
- 每个 Pull Request 聚焦一个主题。
- 只提交你有权按项目许可证贡献的内容。

## 新增或更新收录

1. 在 `src/<一级分类>/<二级分类>/<作者>/` 下新建或更新叶目录。
2. 添加 `AGENTS.md` 放置收录正文。可选语言版本使用 `AGENTS_<语言>.md`,例如 `AGENTS_zh-CN.md`。
3. 在同目录添加 `index.yml`:

```yaml
title: 收录标题
description:
  - zh-CN: 用于生成索引的单行简介
tags:
  - 示例
url: ./AGENTS.md
author: https://github.com/your-name
```

4. 阅读 [src 收录说明](./src/README.md) 了解完整元信息、命名与目录约束。
5. 在仓库根目录运行本地检查:

```text
python -m pip install -r scripts/requirements.txt
python scripts/check_src.py
```

叶目录必须包含 `AGENTS.md` 与 `index.yml`。`description` 是语言到简介的映射数组;`url` 仅允许 `./AGENTS.md` 或路径文件名严格为 `AGENTS.md` 的 http/https URL(不读取目标内容)。不要在叶目录添加符号链接或无关文件。目录名必须可跨平台移植;元信息不得包含未知字段、重复 YAML 键,也不要让会被 YAML 解析为布尔、数字、日期或空值(null)的内容不加引号。不正确的目录结构会被跳过并输出 warning;元信息无效会作为 error 使校验不通过。

## 报告问题

请使用 [Issue 表单](https://github.com/JularDepick/AGENTS.md-Best-Practices/issues/new/choose)。报告问题时请附上运行的命令、预期结果与实际结果、操作系统、Python 与 PyYAML 版本,以及可得时的 JSON 输出。提议新收录时请说明目标分类与守则要解决的问题。

## 提议代码或工作流改动

CI 使用 Python 3.13,提交 Pull Request 前必须通过上面的校验命令。要在本地查看生成后的索引:

```text
python scripts/build_skill.py --target repo
python scripts/build_skill.py --target package
```

`SKILL.md` 的索引与 `agents-md-best-practices/md/` 中的文件由 CI 维护。不要手改生成的索引段落,也不要提交 `md/` 副本。本地运行构建命令只用于验证,提交前请还原生成输出。

Pull Request 会运行 `检查 src 收录变动` 工作流。它会校验本次改动的叶目录;若改动涉及 `scripts/`、`.github/workflows/` 或 `.github/scripts/` 下的文件,则校验整个收录集,并将摘要写入 Actions 任务摘要。请解决所有错误后再请求审阅。

## Pull Request 检查清单

- [ ] 我已阅读贡献指南与行为准则。
- [ ] 变更聚焦单一主题,并在适用时关联 Issue。
- [ ] 已在本地运行 `python scripts/check_src.py` 并通过。
- [ ] 新增或修改的叶目录包含 `AGENTS.md` 与 `index.yml`,以及需要的语言版本,未放入无关文件或符号链接。
- [ ] 未提交生成的 `md/` 副本,也未手改生成的索引。
- [ ] 行为或用法变化时,已同步更新相关文档的中英文版本。
- [ ] 避免无关的格式调整或重构。

## 审阅与许可

维护者会审阅 Pull Request,并可能为保持收录一致而提出修改。你贡献的内容将按 [MIT 许可证](./LICENSE) 授权。
