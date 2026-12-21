# 项目信息

本文档由本地根目录 `AGENTS.md` 第二部迁移而来;根目录 `AGENTS.md` 被 git 忽略,不随仓库分发,本文档随仓库分发。已启用以下章节: 概述、技术栈、架构、目录结构、工作流程、开发时配置文件、设计细节、版本号索引、快捷命令、辅助脚本、GitHub Actions 工作流。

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

- `src/` 是收录内容的唯一来源。叶目录存放 `index.yml`、本地来源时必需的 `AGENTS.md` 与可选的 `AGENTS_<语言>.md`。`index.yml` 保存 `title`、多语言 `description`、`tags`、`url` 与 `author`;`url` 是主 `AGENTS.md` 的来源,仅允许 `./AGENTS.md` 或文件名严格为 `AGENTS.md` 的 http/https URL。PR 校验不读取目标内容;远程 `url` 在打包时优先获取正文,失败时回退本地 `AGENTS.md`;叶目录可省略本地 `AGENTS.md`。
- `src/tags.json` 由开发者及其 Agent 手动维护,顶层为“语言标记 -> 标签文案”对象数组,所有语言文案的并集构成 `index.yml` 的 tags 允许集合。PR 校验将其作为阻断 errors;SKILL 打包作为软校验 warnings(不跳过文档)。
- `agents-md-best-practices/SKILL.md` 是技能入口,尾部的 `## 索引` 段落由构建脚本根据 `src/` 与 `index.yml` 生成。索引为每个主文件与语言版本各生成一行。
- 索引有仓库与包内两种视图: 本地 `./AGENTS.md` 在 `--target repo` 下链接 `../src/` 源文件,远程 `url` 在仓库视图链接来源 URL;`--target package` 下两类条目都链接 `./md/` 副本,远程正文由打包时从 `url` 获取。分支工作流回写仓库视图,zip 使用包内视图。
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
│   ├── tags.json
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

- PR 的 `opened`、`synchronize`、`reopened`、`edited` 事件触发 `.github/workflows/check-src.yml`;`edited`(含标题或正文编辑)也执行真实校验,不再用 job 级条件跳过而产生 skipped success。
- 工作流检出 PR 合并提交:当 `HEAD` 有两个父提交时取 `HEAD^1` 为基线,否则回退到 `pull_request.base.sha`,再执行 `python scripts/check_src.py --base-ref <sha>`。一般只检查 `src/` 变动所在叶目录;若 PR 触及 `scripts/`、`.github/workflows/`、`.github/scripts/` 或 `src/tags.json`,则对当前仓库执行全量校验。
- 校验覆盖目录结构、文件可移植名称、符号链接(含 Git 索引 mode `120000` 在 `core.symlinks=false` 下呈现的普通文件)、重复 YAML 键、`index.yml` 字段、`url` 语法/主机/端口与文件名、`author` URL、`tags` 允许集合、大小写折叠后的包名冲突与 `SKILL.md` 索引标题存在性。
- 叶级结构问题(层级、目录名、符号链接、缺少必需文件、多余文件或子目录、包名冲突)会被跳过并记录到 `warnings`,不使校验失败;包名冲突只要任一方受影响都会 warning,跳过实际未入选的叶。`index.yml` 字段/`url`/`author`/`tags` 超出允许集合、`tags.json` 缺失或非法、缺少 `src/`、`SKILL.md` 缺少索引标题、git diff 或内部失败记录到 `errors`,使校验不通过。
- 校验结果以 JSON 输出 `ok`、`checked_leaves`、`errors`、`warnings`;仅有 warnings 时 `ok: true`、退出码 0,存在 errors 为 1,缺少 PyYAML 为 2。手动运行且不传 `--base-ref` 时检查整个 `src/`。
- 同一 PR 的校验使用并发组并取消进行中的旧运行。工作流保存 JSON 报告,由 `.github/scripts/render_check_result.py` 校验报告结构后在任务摘要中输出范围、叶目录、错误表与警告表,并分别输出最多前 10 条 `::error` 与 `::warning` 注解(GitHub 单步上限);最后按校验退出码决定任务状态。

### 索引同步与分支打包

- `.github/workflows/package-skill.yml` 的分支推送触发路径为 `src/**`、`scripts/build_skill.py`、`scripts/practices.py`、`scripts/requirements.txt`、`agents-md-best-practices/SKILL.md` 与该工作流文件本身。
- 分支作业是同一引用并发组,启用取消进行中的运行。回写前拉取触发分支最新远端提交并执行 `python scripts/build_skill.py --target repo`,仅将 `SKILL.md` 的索引改动提交并推送回触发分支;推送被拒时最多尝试三次(首次与最多两次重试)。
- 回写或无变化退出后执行 `python scripts/build_skill.py --target package`: 在临时目录写入 `md/` 副本和 `.gitkeep`,再整体替换原目录,并按包内链接重写工作区中的 `SKILL.md`。这份包内视图不提交,只用于压缩。
- 打包步骤将 `agents-md-best-practices/` 连同生成内容压成 zip,并以解压清单与工作区 `md/` 清单比对自检;上传为 `skill-package-<实际构建提交的完整哈希>-<run_attempt>` 工作流产物。

### Release 打包

- Release 发布的 `published` 事件触发同一工作流,在标签提交上执行 `--target package`;不提交或回写分支。
- 压缩包命名为 `SKILL-agents-md-best-practices-<tag>.zip`;tag 中的 `/` 在文件名中替换为 `-`,通过 `gh release upload --clobber` 上传到原 tag 的 Release 资产。
- 打包流程不执行完整收录校验。`build_skill.py --target package` 会从远程 `url` 获取主 `AGENTS.md` 正文并写入 `md/` 副本;获取失败时若本地存在 `AGENTS.md` 则回退本地文件,二者都不可用才记录 `source_fetch_failed` warning 并跳过该叶目录;其余收录继续。`index.yml` 与 `src/tags.json` 不进入技能包。`build_skill.py` 跳过不合格的叶目录(结构、字段、`url`、`author`、包名冲突),把原因写入 JSON 的 `warnings` 并输出 `::warning` 注解到 CI 控制台;其余收录继续生成索引和副本。tags 超出 `src/tags.json` 允许集合是软校验:只追加 warning,文档仍进入技能包。`src/tags.json` 缺失或非法时构建记 warning 并跳过 tags 允许集合检查。只有缺少 `src/`、`SKILL.md` 缺少 `## 索引` 标题或写入失败等整体性错误才使构建失败;整体失败仍会带回已收集的 warnings 并输出注解,且不留下半写入的 `md/` 或索引。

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
- 生成的索引表列依次为文档、一级分类、二级分类、作者、标签、简述。本地 `./AGENTS.md` 在仓库视图链接 `../src/...`,远程 http/https `url` 在仓库视图链接来源 URL;包内视图两类条目都链接 `./md/...`,远程条目正文由打包时从 `url` 获取。`author` 为 http/https URL 时以作者目录名为文本渲染为链接。`description` 的多个语言项按 `语言: 简介` 用 `<br>` 连接展示。
- 技能目录、入口、文件名、索引标题、叶层级、变体模式、保留设备名与字段集合等常量集中在 `scripts/practices.py` 第 16 至 30 行的 `SRC_DIRNAME`、`SKILL_DIRNAME`、`MD_DIRNAME`、`SKILL_FILENAME`、`SKILL_INDEX_HEADING`、`AGENTS_FILENAME`、`INDEX_FILENAME`、`README_FILENAME`、`TAGS_FILENAME`、`KEEP_FILENAME`、`LEAF_DEPTH`、`AGENTS_VARIANT_PATTERN`、`WINDOWS_RESERVED_NAMES`、`INDEX_REQUIRED_FIELDS` 与 `INDEX_ALLOWED_FIELDS`。
- 索引表的表头定义在 `scripts/build_skill.py` 第 52 行的 `TABLE_HEADER`。

## 版本号索引

- 当前版本: `v0.4.0`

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
| `scripts/check_src.py` | 全量或以 Git 引用为基准校验 `src/`、`tags.json` 与 `SKILL.md` 索引标题;叶级结构问题记入 `warnings` 并跳过,元信息/`url`/`author`/tags 越界/`tags.json` 非法/仓库级错误记入 `errors`;`scripts/`、`.github/workflows/`、`.github/scripts/` 或 `src/tags.json` 变动触发全量校验;输出 JSON,通过退出码 0、errors 1、缺少依赖 2 |
| `scripts/build_skill.py` | 以 `--target repo` 或 `--target package` 重写索引,包内视图同时构造 `md/`;跳过不合格叶目录并把警告写入 JSON 与 `::warning` 注解,tags 越界作为软校验警告不跳过文档,原子写入并保留权限;整体失败仍输出已收集 warnings,JSON、退出码 1,缺少依赖 2 |
| `scripts/practices.py` | 公用的目录、文件名、冲突键、目录名、主机/端口/URL 校验、tags 词表解析、Git 符号链接检测、元信息解析、结构发现与重复键拒绝的 YAML 读取 |
| `scripts/requirements.txt` | PyYAML 6.0.3 依赖声明 |
| `.github/scripts/render_check_result.py` | 校验报告结构后将 JSON 输出为 Actions 任务摘要与最多各 10 条 `::error`/`::warning` 注解;报告格式错误时退出 1 |

## GitHub Actions 工作流

- `.github/workflows/check-src.yml`: 在 `pull_request` 的 `opened`、`synchronize`、`reopened`、`edited` 上运行(所有事件均实际执行校验,无 job 级 skipped);检出完整历史,从合并提交父级或事件 payload 确定实际基线后执行校验脚本;权限为只读仓库内容。PR 并发组启用取消旧运行,校验 JSON 经 `.github/scripts/render_check_result.py` 写入任务摘要并输出最多各 10 条错误与警告注解,再按退出码决定任务状态。
- `.github/workflows/package-skill.yml`: 在列出的分支推送路径、Release 发布时运行;需要 `contents: write` 权限以回写 `SKILL.md`、推送提交并上传 Release 资产。
- 分支推送运行先同步最新远端并重试回写仓库版索引,随后生成包内视图并打包;使用引用级并发组并取消进行中的运行。
- Release 发布运行在标签提交上生成包内索引,不提交分支,将压缩包上传到 Release 资产。
