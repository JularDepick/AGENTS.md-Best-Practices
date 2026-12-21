# src 收录说明

`src/` 是收录内容的唯一来源。技能包中的 Markdown 副本与 `SKILL.md` 索引均由构建脚本根据此目录生成。

## 目录结构

```text
src/
├── README.md
├── tags.json
└── <一级分类>/
    └── <二级分类>/
        └── <作者>/
            ├── AGENTS.md
            ├── AGENTS_<语言>.md    # 可选的多语言版本
            └── index.yml
```

- 每篇收录放在 `src/一级分类/二级分类/作者/` 的叶目录中。
- 叶目录必须包含 `index.yml`,可附带语言版本。`url` 省略或为 `./AGENTS.md` 时,叶目录必须同时包含 `AGENTS.md`;`url` 为远程 http/https 地址时,可不在叶目录保留 `AGENTS.md`,CI 打包时从该 URL 获取 `AGENTS.md` 正文。语言版本文件名必须匹配 `^AGENTS_[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*\.md$`:仅使用 ASCII 字母数字段,段间用单个连字符,不允许首尾或连续连字符,例如 `AGENTS_zh-CN.md`。
- 非叶层级只放目录、`README.md`,以及 `src/` 根层的 `tags.json`;叶目录不放子目录或其它文件。
- 各级目录名不得包含控制字符或 Windows 非法字符,不得以空格或点结尾,也不得使用 `CON`、`NUL` 等保留设备名。
- `src/` 内不允许符号链接,包括目录、文档与 `index.yml`;Git 索引 mode `120000` 的条目即使因 `core.symlinks=false` 在工作区呈现为普通文件,也按符号链接拒绝。
- 技能包中副本的文件名由路径生成: `一级分类_二级分类_作者_原文件名`。生成名按 Unicode NFC 规范化并忽略大小写后不得冲突。
- 每个 `AGENTS_<语言>.md` 都会在索引中单独成行,链接文本在标题后附加语言标记,例如 `标题 (zh-CN)`。
- 不正确的结构(层级、目录名、符号链接、缺少必需文件、多余文件或子目录、包名冲突)会被跳过并在 `warnings` 中记录;校验脚本仍返回 `ok: true` 和退出码 0。构建脚本跳过不合格叶目录,继续处理其余收录,并把警告输出为 CI 控制台的 `::warning` 注解。

## 标签词表

`src/tags.json` 由开发者及其 Agent 手动维护,顶层是数组;每个元素是一个逻辑标签的“语言标记 -> 文案”映射,例如:

```json
[
  {"zh-CN": "通用", "en-US": "general"},
  {"zh-CN": "文档", "en-US": "documentation"}
]
```

- 允许集合是 `src/tags.json` 中所有语言文案的并集;各 `index.yml` 的 `tags` 元素必须属于该集合。
- PR 校验把越界标签视为 `errors` 并阻断;SKILL 打包构建是软校验,越界标签只记入 `warnings`,不跳过该叶目录,仍继续生成副本和索引。
- `src/tags.json` 缺失、不是合法 JSON、顶层不是数组或条目文案非法时:PR 校验记入 `errors`;打包构建记入 `warnings` 并跳过允许集合检查。
- 仅修改 `src/tags.json` 也会触发全量校验(重新校验所有既有叶目录的 tags)。

## index.yml

`index.yml` 描述同目录下的 `AGENTS.md`,只允许以下字段:

| 字段 | 必填 | 类型 | 说明 |
|:---:|:---:|:---:|:---:|
| `title` | 是 | 字符串 | 文档标题,单行非空 |
| `description` | 是 | 数组 | 每项为语言到简介的映射,如 `- zh-CN: 简介`;语言标记不重复,简介单行非空。也兼容旧版单行字符串 |
| `tags` | 否 | 字符串数组或空 | 标签须属于 `src/tags.json` 的允许集合;每个元素单行非空且不重复;可省略或留空 |
| `url` | 否 | 字符串 | 主 `AGENTS.md` 的来源:省略时默认 `./AGENTS.md`;仅允许 `./AGENTS.md` 或带有效主机与端口(1..65535)的 `http`/`https` URL,URL 路径的文件名必须严格为 `AGENTS.md`;远程地址在打包时优先获取正文,失败时回退本地 `AGENTS.md` |
| `author` | 否 | 字符串 | 作者名称或主页 URL,单行非空;http/https URL 须语法有效并渲染为链接,其它文本按普通文本转义显示 |

- 不允许未知字段与重复键。
- `title`、`description` 中的简介、`tags` 元素等文本字段必须是字符串;会被 YAML 解析为布尔、数字、日期或空值(null)的内容需加引号,例如 `title: "on"`。
- `url` 只做语法、主机、端口和文件名校验,PR 校验不访问目标,也不校验文件内容。`./AGENTS.md` 之外的本地路径、非 http/https 协议、无效主机或端口、文件名不是 `AGENTS.md` 的 URL 都会被拒绝。
- 远程 `url` 只在 `build_skill.py --target package` 时用于获取主 `AGENTS.md` 正文并写入包内 `md/` 副本。获取失败时若叶目录存在本地 `AGENTS.md`,会输出 `source_fetch_failed` warning 并回退到本地文件;两者都不可用才跳过该叶目录,不会留下半写入包。`--target repo` 不获取远程正文,仓库视图索引链接到该 URL。
- 叶级结构问题记入 `warnings`(跳过)不使校验失败;`index.yml` 字段、`url`、`author` 或 tags 允许集合错误、`src/tags.json` 缺失或非法、缺少 `src/`、`SKILL.md` 缺少索引标题、git diff 或内部失败记入 `errors`,校验退出码为 1。

示例:

```yaml
title: Agent开发时守则细则
description:
  - zh-CN: 涵盖git规范、文档维护、代码规范、前端规范、版本管理等通用开发守则
tags:
  - git
  - 文档
url: ./AGENTS.md
author: https://github.com/JularDepick
```

## 本地检查

安装依赖并在仓库根目录运行:

```text
python -m pip install -r scripts/requirements.txt
python scripts/check_src.py
```

脚本以 JSON 输出 `ok`、`checked_leaves`、`errors` 与 `warnings`;校验通过(包括仅有结构警告)退出码为 0,存在 `errors` 为 1,缺少 PyYAML 为 2。`--base-ref <引用>` 只检查该 Git 引用到 `HEAD` 之间的 `src/` 变动;若变动命中 `scripts/`、`.github/workflows/`、`.github/scripts/` 或 `src/tags.json`,则改为全量校验已有收录。CI 中渲染器把 `errors` 输出为错误注解,把 `warnings` 输出为 `::warning` 注解并写入任务摘要。

## 本地构建

```text
python scripts/build_skill.py --target repo
python scripts/build_skill.py --target package
```

`repo` 只重写 `SKILL.md` 索引:本地 `./AGENTS.md` 链接指向 `src/` 源文件,远程 `url` 条目链接到来源 URL。`package` 在 `agents-md-best-practices/md/` 生成副本,仓库条目与远程条目都在包内索引链接到 `md/` 副本;远程条目的正文由 `url` 获取,`index.yml` 与 `src/tags.json` 不进入技能包。构建脚本不做完整收录校验:结构或 `index.yml` 不合格的叶目录会被跳过并输出警告,不会阻断其他收录;远程获取失败时优先回退本地 `AGENTS.md` 并记入 `source_fetch_failed` warning,本地也不存在才跳过该叶目录;tags 超出 `src/tags.json` 允许集合只输出软校验警告,文档仍会进入包内;缺少 `src/`、`SKILL.md` 缺少 `## 索引` 标题或写入失败时才整体失败。JSON 结果的 `warnings` 列出所有警告与跳过项,同时以 `::warning` 注解输出到控制台。

可修改的检查范围与命名约定见 [项目信息](../AGENTS.project.md) 与 `scripts/practices.py`。
