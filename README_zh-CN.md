<div align="center">

# AGENTS.md-Best-Practices

[![Version](https://img.shields.io/badge/Version-0.3.0-green)](https://github.com/JularDepick/AGENTS.md-Best-Practices/releases/tag/v0.3.0)
[![Copyright](https://img.shields.io/badge/Copyright-JularDepick-0066AA)](./COPYRIGHT)
[![MIT](https://img.shields.io/badge/License-MIT-yellow)](./LICENSE)

[[English]](./README.md)
[[简体中文]](./README_zh-CN.md)

</div>

一个遵守 [AGENTS.md 开放规范](https://github.com/agentsmd/agents.md) 的通用提示词工程最佳实践集。

## 特性

- 按 `一级分类/二级分类/作者` 组织收录,每篇 `AGENTS.md` 旁以 `index.yml` 记录标题、简介与标签。
- 提供 [SKILL.md](./agents-md-best-practices/SKILL.md) 技能入口,按索引选择并加载文档。
- PR 自动校验 `src/` 收录结构与 `index.yml` 格式。
- 分支推送自动从 `src/` 构造技能包内容并回写 `SKILL.md` 索引;Release 发布时上传技能包资产。

## 快速开始

### 作为 AGENTS.md

根据 [src 收录说明](./src/README.md) 选择合适的 `AGENTS.md`,下载到自己的项目根目录,运行本地 Agent 后提示加载即可。

### 作为 SKILL.md

从 GitHub Release 下载 `SKILL-agents-md-best-practices-<tag>.zip`,解压后将 `agents-md-best-practices/` 目录放入本地 Agent 的技能目录,运行本地 Agent 后提示加载技能即可。

## 收录内容

完整索引见 [SKILL.md 的索引段落](./agents-md-best-practices/SKILL.md#索引),该段落由 CI 根据 `src/` 自动生成。

## 贡献指南

欢迎通过以下方式参与贡献:

1. 提交收录: 按 [src 收录说明](./src/README.md) 新增 `AGENTS.md`,并在同目录补齐 `index.yml`。
2. 报告问题: 提交 Issue 反馈问题或提出改进建议。
3. 完善文档: 优化现有文档或翻译多语言版本。
4. 功能开发: 实现新功能或优化工作流。

在仓库根目录执行 `python scripts/check_src.py` 可手动检查收录,脚本输出 JSON 结果。

## 许可证

本项目采用 [MIT 许可证](./LICENSE)。

版权所有 &copy; 2026 [JularDepick](https://github.com/JularDepick),详见 [COPYRIGHT](./COPYRIGHT)。
