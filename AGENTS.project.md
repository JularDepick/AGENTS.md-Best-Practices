# 项目信息

本文档由本地根目录 `AGENTS.md` 第二部迁移而来;该文件被 git 忽略,不随仓库分发。已启用以下章节: 概述、技术栈、架构、目录结构、工作流程、开发时配置文件、设计细节、版本号索引、快捷命令、辅助脚本、GitHub Actions 工作流。

## 概述

- 项目名称: AGENTS.md-Best-Practices
- 项目简称: agents-md-best-practices
- 项目定位: 收录遵守 AGENTS.md 开放规范的通用提示词工程最佳实践,并以 Agent 技能包形式分发。
- 当前收录: `develop/general-methodology/JularDepick` 下的一份通用开发守则。
- 项目作者: [JularDepick](https://github.com/JularDepick)
- 贡献入口: [CONTRIBUTING.md](./CONTRIBUTING.md)、[CONTRIBUTING_zh-CN.md](./CONTRIBUTING_zh-CN.md) 与 [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md);Issue 表单与 PR 模板位于 `.github/`。

## 技术栈

| 用途 | 技术 |
|:---:|:---:|
| 收录内容 | Markdown、YAML |
| 校验与构建脚本 | Python 3.13 |
| YAML 解析 | PyYAML 6.0.3 |
| 自动化与分发 | GitHub Actions、zip |

## 架构

- `src/` 是收录内容的唯一来源。叶目录存放 `AGENTS.md`、可选的 `AGENTS_<语言>.md` 与 `index.yml`。`index.yml` 保存 `title`、多语言 `description`、`tags`、`url` 与 `author`;`url` 仅允许 `./AGENTS.md` 或文件名严格为 `AGENTS.md` 的 http/https URL,不读取目标内容。
- `agents-md-best-practices/SKILL.md` 是技能入口,尾部的 `## 索引` 段落由构建脚本根据 `src/` 与 `index.yml` 生成。索引为每个主文件与语言版本各生成一行。
- 索引有仓库与包内两种视图: 本地 `./AGENTS.md` 在 `--target repo` 下链接 `../src/` 源文件,在 `--target package` 下链接 `./md/` 副本;远程 `url` 直接链接到该地址。分支工作流回写仓库视图,zip 使用包内视图。
- `agents-md-best-practices/md/` 入库只保留 `.gitkeep`,不保存文档副本。打包时先在临时目录完成副本,再整体替换 `md/`,生成副本不进入版本控制。
- `scripts/check_src.py` 负责 PR 变动校验与开发者手动校验;`scripts/build_skill.py` 负责构造技能包内容并刷新 `SKILL.md` 索引;`scripts/practices.py` 保存共享约定。
- GitHub Actions 分两条流程: PR 触发收录校验;分支推送与 Release 发布触发技能包构建。

## 目录结构

```text
AGENTS.md-Best-Practices/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug-report.yml
│   │   ├── config.yml
│   │   ├── feature-request.yml
│   │   └── new-guideline.yml
│   ├── scripts/
│   │   └── render_check_result.py
│   ├── workflows/
│   │   ├── check-src.yml
│   │   └── package-skill.yml
│   └── pull_request_template.md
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
├── .gitignore
├── AGENTS.project.md
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── CONTRIBUTING_zh-CN.md
├── COPYRIGHT
├── LICENSE
├── README.md
└── README_zh-CN.md
```

## 工作流程

### 收录变动校验

- PR 的 `opened`、`synchronize`、`reopened`、`edited` 事件触发 `.github/workflows/check-src.yml`;`edited` 仅在基线分支变化时运行,修改标题或正文不重跑。
- 工作流检出 PR 合并提交:当 `HEAD` 有两个父提交时取 `HEAD^1` 为基线,否则回退到 `pull_request.base.sha`,再执行 `python scripts/check_src.py --base-ref <sha>`。一般只检查 `src/` 变动所在叶目录;若 PR 触及 `scripts/`、`.github/workflows/` 或 `.github/scripts/`,则对当前仓库执行全量校验。
- 校验覆盖目录结构、文件可移植名称、符号链接、重复 YAML 键、`index.yml` 字段、`url` 语法与文件名、大小写折叠后的包名冲突与 `SKILL.md` 索引标题存在性。
- 不正确的结构(层级、目录名、符号链接、缺少必需文件、多余文件或子目录、包名冲突)会被跳过并记录到 `warnings`,不使校验失败;`index.yml` 的字段或 `url` 无效记录到 `errors`,使校验不通过。
- 校验结果以 JSON 输出 `ok`、`checked_leaves`、`errors`、`warnings`;通过(含仅有结构警告)退出码为 0,存在元信息错误为 1,缺少 PyYAML 为 2。手动运行且不传 `--base-ref` 时检查整个 `src/`。
- 同一 PR 的校验使用并发组并取消进行中的旧运行。工作流保存 JSON 报告,由 `.github/scripts/render_check_result.py` 校验报告结构后在任务摘要中输出范围、叶目录、错误表与警告表,并分别输出最多前 10 条 `::error` 与 `::warning` 注解(GitHub 单步上限);最后按校验退出码决定任务状态。

### 索引同步与分支打包

- `.github/workflows/package-skill.yml` 的分支推送触发路径为 `src/**`、`scripts/build_skill.py`、`scripts/practices.py`、`scripts/requirements.txt`、`agents-md-best-practices/SKILL.md` 与该工作流文件本身。
- 分支作业是同一引用并发组,启用取消进行中的运行。回写前拉取触发分支最新远端提交并执行 `python scripts/build_skill.py --target repo`,仅将 `SKILL.md` 的索引改动提交并推送回触发分支;推送被拒时最多尝试三次(首次与最多两次重试)。
- 回写或无变化退出后执行 `python scripts/build_skill.py --target package`: 在临时目录写入 `md/` 副本和 `.gitkeep`,再整体替换原目录,并按包内链接重写工作区中的 `SKILL.md`。这份包内视图不提交,只用于压缩。
- 打包步骤将 `agents-md-best-practices/` 连同生成内容压成 zip,并以解压清单与工作区 `md/` 清单比对自检;上传为 `skill-package-<实际构建提交的完整哈希>-<run_attempt>` 工作流产物。

### Release 打包

- Release 发布的 `published` 事件触发同一工作流,在标签提交上执行 `--target package`;不提交或回写分支。
- 压缩包命名为 `SKILL-agents-md-best-practices-<tag>.zip`;tag 中的 `/` 在文件名中替换为 `-`,通过 `gh release upload --clobber` 上传到原 tag 的 Release 资产。
- 打包流程不执行完整收录校验。`build_skill.py` 跳过不合格的叶目录(结构、字段、`url`、包名冲突),把原因写入 JSON 的 `warnings` 并输出 `::warning` 注解到 CI 控制台;其余收录继续生成索引和副本。只有缺少 `src/`、`SKILL.md` 缺少 `## 索引` 标题或写入失败等整体性错误才使构建失败,失败不留下半写入的 `md/` 或索引。

## 开发时配置文件

| 文件 | 作用 |
|:---:|:---:|
| `.github/workflows/check-src.yml` | PR 收录变动校验、任务摘要与错误/警告注解工作流 |
| `.github/workflows/package-skill.yml` | 索引同步、分支打包与 Release 资产上传工作流 |
| `.github/scripts/render_check_result.py` | 将校验 JSON 渲染为 GitHub Actions 任务摘要与错误/警告注解 |
| `.github/ISSUE_TEMPLATE/*.yml` | 新增收录、问题反馈与功能建议的 Issue 表单及快速链接 |
| `.github/pull_request_template.md` | 双语 PR 变更说明与贡献者自检清单 |
| `scripts/requirements.txt` | 声明校验与构建脚本使用的 PyYAML 6.0.3 依赖 |
| `.gitignore` | 忽略生成的 Markdown 副本,保留 `md/.gitkeep` 与 `AGENTS.project.md` |

## 设计细节

- 技能包目录名 `agents-md-best-practices`,入口 `SKILL.md`,生成目录 `md/`,保留占位 `.gitkeep`,索引标题 `## 索引`。
- 技能包内副本命名: `{一级分类}_{二级分类}_{作者}_{源文件名}`;多个语言版本各自成行,行标签在标题后附加 `(<语言>)`。
- 分支 zip 命名: `SKILL-agents-md-best-practices-<实际构建提交的7位哈希>.zip`;Actions 产物命名: `skill-package-<实际构建提交的完整哈希>-<run_attempt>`。若回写期间远端推进,实际构建提交可能晚于触发提交。Release zip 命名: `SKILL-agents-md-best-practices-<tag>.zip`,其中 `/` 替换为 `-`。
- 生成的索引表列依次为文档、一级分类、二级分类、作者、标签、简述。本地 `./AGENTS.md` 在仓库视图链接 `../src/...`,包内视图链接 `./md/...`;远程 http/https `url` 直接作为文档链接。`author` 为 http/https URL 时以作者目录名为文本渲染为链接。`description` 的多个语言项按 `语言: 简介` 用 `<br>` 连接展示。
- 技能目录、入口、文件名、索引标题、叶层级、变体模式、保留设备名与字段集合等常量集中在 `scripts/practices.py` 第 13 至 26 行的 `SRC_DIRNAME`、`SKILL_DIRNAME`、`MD_DIRNAME`、`SKILL_FILENAME`、`SKILL_INDEX_HEADING`、`AGENTS_FILENAME`、`INDEX_FILENAME`、`README_FILENAME`、`KEEP_FILENAME`、`LEAF_DEPTH`、`AGENTS_VARIANT_PATTERN`、`WINDOWS_RESERVED_NAMES`、`INDEX_REQUIRED_FIELDS` 与 `INDEX_ALLOWED_FIELDS`。
- 索引表的表头定义在 `scripts/build_skill.py` 第 47 行的 `TABLE_HEADER`。

## 版本号索引

- 当前版本: `v0.3.0`

## 快捷命令

在仓库根目录执行:

```text
python -m pip install -r scripts/requirements.txt
python scripts/check_src.py
python scripts/check_src.py --base-ref origin/main
python scripts/build_skill.py --target repo
python scripts/build_skill.py --target package
```

## 辅助脚本

| 脚本 | 功能 |
|:---:|:---:|
| `scripts/check_src.py` | 全量或以 Git 引用为基准校验 `src/` 与 `SKILL.md` 索引标题;结构问题记入 `warnings` 并跳过,`index.yml` 与 `url` 错误记入 `errors`;`scripts/`、`.github/workflows/` 或 `.github/scripts/` 变动触发全量校验;输出 JSON,通过退出码 0、元信息错误 1、缺少依赖 2 |
| `scripts/build_skill.py` | 以 `--target repo` 或 `--target package` 重写索引,包内视图同时构造 `md/`;跳过不合格叶目录并把警告写入 JSON 与 `::warning` 注解,原子写入;整体失败输出 JSON、退出码 1,缺少依赖 2 |
| `scripts/practices.py` | 公用的目录、文件名、冲突键、目录名与 URL 校验、元信息解析、结构发现与重复键拒绝的 YAML 读取 |
| `scripts/requirements.txt` | PyYAML 6.0.3 依赖声明 |
| `.github/scripts/render_check_result.py` | 校验报告结构后将 JSON 输出为 Actions 任务摘要与最多各 10 条 `::error`/`::warning` 注解;报告格式错误时退出 1 |

## GitHub Actions 工作流

- `.github/workflows/check-src.yml`: 在 `pull_request` 的 `opened`、`synchronize`、`reopened`、`edited` 上运行,其中 `edited` 仅在基线分支变化时执行;检出完整历史,从合并提交父级或事件 payload 确定实际基线后执行校验脚本;权限为只读仓库内容。PR 并发组启用取消旧运行,校验 JSON 经 `.github/scripts/render_check_result.py` 写入任务摘要并输出最多各 10 条错误与警告注解,再按退出码决定任务状态。
- `.github/workflows/package-skill.yml`: 在列出的分支推送路径、Release 发布时运行;需要 `contents: write` 权限以回写 `SKILL.md`、推送提交并上传 Release 资产。
- 分支推送运行先同步最新远端并重试回写仓库版索引,随后生成包内视图并打包;使用引用级并发组并取消进行中的运行。
- Release 发布运行在标签提交上生成包内索引,不提交分支,将压缩包上传到 Release 资产。
