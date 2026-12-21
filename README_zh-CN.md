<div align="center">

# AGENTS.md-Best-Practices

[![Version](https://img.shields.io/badge/Version-0.4.0-green)](https://github.com/JularDepick/AGENTS.md-Best-Practices/releases/tag/v0.4.0)
[![Copyright](https://img.shields.io/badge/Copyright-JularDepick-0066AA)](./COPYRIGHT)
[![MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-orange)](./LICENSE)

[[English]](./README.md)
[[简体中文]](./README_zh-CN.md)

</div>

一个遵守 [AGENTS.md 开放规范](https://github.com/agentsmd/agents.md) 的通用提示词工程最佳实践集。

## 特性

- 按 `一级分类/二级分类/作者` 组织收录,每篇 `AGENTS.md` 旁以 `index.yml` 记录标题、多语言简介、标签、来源 URL 与作者。
- 提供 [SKILL.md](./agents-md-best-practices/SKILL.md) 技能入口;索引逐项列出主文件与可选语言版本。本地 `./AGENTS.md` 条目在仓库中链接到 `src/` 源文件,技能包内链接到 `md/` 副本。远程 `url` 条目在仓库视图链接到来源 URL;打包时从该 URL 获取 `AGENTS.md` 正文并在包内生成 `md/` 副本,获取失败时回退到本地 `AGENTS.md`。
- PR 自动校验 `src/` 收录结构、`index.yml` 元信息,并依据 `src/tags.json` 检查标签是否超出允许集合;叶级结构问题以 warning 跳过,元信息或标签错误使检查失败;改动 `scripts/`、`.github/workflows/`、`.github/scripts/` 下的文件或 `src/tags.json` 时执行全量校验。
- 分支推送自动从 `src/` 构造技能包内容并回写 `SKILL.md` 的仓库版索引;Release 发布时上传技能包资产。

## 快速开始

### 作为 AGENTS.md

在 [SKILL.md 索引](./agents-md-best-practices/SKILL.md#索引) 中按分类选择合适的 `AGENTS.md`,下载到自己的项目根目录,运行本地 Agent 后提示加载即可。

### 作为 SKILL.md

从 GitHub Release 下载 `SKILL-agents-md-best-practices-<tag>.zip`,解压后将 `agents-md-best-practices/` 目录放入本地 Agent 的技能目录,运行本地 Agent 后提示加载技能即可。

## 收录内容

完整索引见 [SKILL.md 的索引段落](./agents-md-best-practices/SKILL.md#索引),该段落由 CI 根据 `src/` 自动生成。本地 `./AGENTS.md` 条目在仓库页面中指向 `src/` 源文件,远程 `url` 条目在仓库页面中指向来源 URL;安装包内两类条目都指向随包生成的 `md/` 副本,远程条目在打包时优先从 `url` 获取 `AGENTS.md` 正文,获取失败时回退到本地副本。

## 贡献指南

欢迎参与贡献! 开始前请阅读 [贡献指南](./CONTRIBUTING_zh-CN.md) 与 [行为准则](./CODE_OF_CONDUCT.md)。

你可以提交新收录、报告问题、改进文档或翻译,或优化校验、打包与工作流。提议新收录时请按 [src 收录说明](./src/README.md) 准备同目录的 `index.yml`。

在仓库根目录安装依赖并检查收录,脚本输出 JSON 结果:

```text
python -m pip install -r scripts/requirements.txt
python scripts/check_src.py
```

## 许可证

本项目采用 [MIT + NO CLAUDE 许可证(MITNC-1.0)](./LICENSE)。

版权所有 &copy; 2026 [JularDepick](https://github.com/JularDepick),详见 [COPYRIGHT](./COPYRIGHT)。
