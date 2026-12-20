# 项目信息

本文档由根目录 [AGENTS.md](./AGENTS.md) 第二部迁移而来,并启用以下章节: 概述、技术栈、架构、目录结构、工作流程、开发时配置文件、设计细节、版本号索引、快捷命令、辅助脚本、GitHub Actions 工作流。

## 概述

- 项目名称: AGENTS.md-Best-Practices
- 项目简称: agents-md-best-practices
- 项目定位: 收录遵守 AGENTS.md 开放规范的通用提示词工程最佳实践,并以 Agent 技能包形式分发。
- 当前收录: `develop/general-methodology/JularDepick` 下的一份通用开发守则。
- 项目作者: [JularDepick](https://github.com/JularDepick)

## 技术栈

| 用途 | 技术 |
|:---:|:---:|
| 收录内容 | Markdown、YAML |
| 校验与构建脚本 | Python 3.13 |
| YAML 解析 | PyYAML |
| 自动化与分发 | GitHub Actions、zip |

## 架构

- `src/` 是收录内容的唯一来源。叶目录存放 `AGENTS.md`、可选的 `AGENTS_<语言>.md` 与 `index.yml`。
- `agents-md-best-practices/SKILL.md` 是技能入口,尾部的 `## 索引` 段落由构建脚本根据 `src/` 与 `index.yml` 生成。
- `agents-md-best-practices/md/` 入库保留目录占位,不保存文档副本。构建时清空占位以外的内容,再从 `src/` 构造 Markdown 副本;生成的副本不进入版本控制。
- `scripts/check_src.py` 负责 PR 变动校验与开发者手动校验;`scripts/build_skill.py` 负责构造技能包内容并刷新 `SKILL.md` 索引。
- GitHub Actions 分两条流程: PR 触发收录校验;分支推送与 Release 发布触发技能包构建。

## 目录结构

```text
AGENTS.md-Best-Practices/
├── .github/
│   └── workflows/
│       ├── check-src.yml
│       └── package-skill.yml
├── agents-md-best-practices/
│   ├── SKILL.md
│   └── md/
│       └── .gitkeep
├── scripts/
│   ├── build_skill.py
│   ├── check_src.py
│   ├── practices.py
│   └── requirements.txt
├── src/
│   ├── README.md
│   └── develop/
│       └── general-methodology/
│           └── JularDepick/
│               ├── AGENTS.md
│               └── index.yml
├── AGENTS.md
├── AGENTS.project.md
├── COPYRIGHT
├── LICENSE
├── README.md
└── README_zh-CN.md
```

## 工作流程

### 收录变动校验

- PR 触发 `.github/workflows/check-src.yml`。
- 工作流以 `pull_request.base.sha` 为基准执行 `python scripts/check_src.py --base-ref <sha>`,检查该 PR 在 `src/` 内引入的目录与 `index.yml` 变动。
- 校验结果以 JSON 输出;存在错误时退出码非零并使 PR 检查失败。手动运行且不传 `--base-ref` 时检查整个 `src/`。

### 索引同步与分支打包

- 涉及 `src/`、构建脚本、工作流或 `SKILL.md` 的分支推送触发 `.github/workflows/package-skill.yml`。
- 工作流执行 `python scripts/build_skill.py`: 清空 `agents-md-best-practices/md/` 中除 `.gitkeep` 外的内容,按 `一级分类_二级分类_作者_原文件名` 复制 Markdown,并重写 `SKILL.md` 的 `## 索引` 段落。
- 工作流只将 `SKILL.md` 的改动提交并推送回触发分支;没有改动时不产生提交。
- 打包脚本将 `agents-md-best-practices/` 连同生成内容压成 zip 并上传为工作流产物,压缩包不包含 `.gitkeep`。

### Release 打包

- Release 发布的 `published` 事件触发同一工作流,在标签提交上构建并在工作区生成索引,但不回写分支。
- 压缩包命名为 `SKILL-agents-md-best-practices-<tag>.zip`,并通过 `gh release upload --clobber` 上传到该 Release 的资产。
- 打包流程不校验 `src/` 结构与 `index.yml` 格式;这些校验由 PR 工作流和本地检查脚本负责。

## 开发时配置文件

| 文件 | 作用 |
|:---:|:---:|
| `.github/workflows/check-src.yml` | PR 收录变动校验工作流 |
| `.github/workflows/package-skill.yml` | 索引同步、分支打包与 Release 资产上传工作流 |
| `scripts/requirements.txt` | 声明校验与构建脚本使用的 PyYAML 依赖 |
| `.gitignore` | 忽略生成的 Markdown 副本,保留 `md/.gitkeep` 与 `AGENTS.project.md` |

## 设计细节

- 技能包目录名 `agents-md-best-practices`,入口 `SKILL.md`,生成目录 `md/`,保留占位 `.gitkeep`,索引标题 `## 索引`。
- 技能包内副本命名: `{一级分类}_{二级分类}_{作者}_{源文件名}`。
- 分支工作流产物命名: `SKILL-agents-md-best-practices-<7位提交哈希>.zip`;Release 产物命名: `SKILL-agents-md-best-practices-<tag>.zip`。
- 生成的索引表列依次为文档、一级分类、二级分类、作者、标签、简述;文档列链接到主文件 `AGENTS.md` 的副本。
- 技能目录、入口、文件名、索引标题与叶层级等常量集中定义在 `scripts/practices.py` 第 8 至 18 行的 `SRC_DIRNAME`、`SKILL_DIRNAME`、`MD_DIRNAME`、`SKILL_FILENAME`、`SKILL_INDEX_HEADING`、`AGENTS_FILENAME`、`INDEX_FILENAME`、`README_FILENAME`、`KEEP_FILENAME`、`LEAF_DEPTH` 与 `AGENTS_VARIANT_PATTERN`。
- 索引表的表头定义在 `scripts/build_skill.py` 第 37 行的 `TABLE_HEADER`。

## 版本号索引

- 当前版本: `v0.3.0`

## 快捷命令

在仓库根目录执行:

```text
python -m pip install -r scripts/requirements.txt
python scripts/check_src.py
python scripts/check_src.py --base-ref origin/main
python scripts/build_skill.py
```

## 辅助脚本

| 脚本 | 功能 |
|:---:|:---:|
| `scripts/check_src.py` | 全量或以 Git 引用为基准校验 `src/` 叶目录结构、文件命名冲突与 `index.yml` 字段,输出 JSON;失败时退出码为 1 |
| `scripts/build_skill.py` | 从 `src/` 复制 Markdown 到技能包 `md/` 并重写 `SKILL.md` 尾部索引;不执行结构或元信息格式校验 |
| `scripts/practices.py` | 公用的目录、文件名与索引约定 |
| `scripts/requirements.txt` | PyYAML 依赖声明 |

## GitHub Actions 工作流

- `.github/workflows/check-src.yml`: 在 `pull_request` 上运行,检出完整历史,以 PR 基线提交执行校验脚本;权限为只读仓库内容。
- `.github/workflows/package-skill.yml`: 在分支推送的 `src/`、构建脚本、工作流或 `SKILL.md` 变动时运行,也在 Release 发布时运行;需要 `contents: write` 权限以回写 `SKILL.md`、推送提交并上传 Release 资产。
- 分支推送运行使用当前引用命名的并发组;构建后仅暂存 `agents-md-best-practices/SKILL.md` 并推送到触发分支,随后上传 zip 工作流产物。
- Release 发布运行使用标签名命名压缩包,不提交分支,将压缩包上传到 Release 资产。
