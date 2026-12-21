# src 收录说明

`src/` 是收录内容的唯一来源。技能包中的 Markdown 副本与 `SKILL.md` 索引均由构建脚本根据此目录生成。

## 目录结构

```text
src/
├── README.md
└── <一级分类>/
    └── <二级分类>/
        └── <作者>/
            ├── AGENTS.md
            ├── AGENTS_<语言>.md    # 可选的多语言版本
            └── index.yml
```

- 每篇收录放在 `src/一级分类/二级分类/作者/` 的叶目录中。
- 叶目录应包含 `AGENTS.md` 与 `index.yml`,可附带语言版本,文件名形如 `AGENTS_zh-CN.md`;语言段只使用字母、数字和连字符。
- 非叶层级只放目录与 `README.md`;叶目录不放子目录或其它文件。
- 各级目录名不得包含控制字符或 Windows 非法字符,不得以空格或点结尾,也不得使用 `CON`、`NUL` 等保留设备名。
- `src/` 内不允许符号链接,包括目录、文档与 `index.yml`。
- 技能包中副本的文件名由路径生成: `一级分类_二级分类_作者_原文件名`。生成名按 Unicode NFC 规范化并忽略大小写后不得冲突。
- 每个 `AGENTS_<语言>.md` 都会在索引中单独成行,链接文本在标题后附加语言标记,例如 `标题 (zh-CN)`。
- 不正确的结构(层级、目录名、符号链接、缺少必需文件、多余文件或子目录、包名冲突)会被跳过并在 `warnings` 中记录;校验脚本仍返回 `ok: true` 和退出码 0。构建脚本跳过不合格叶目录,继续处理其余收录,并把警告输出为 CI 控制台的 `::warning` 注解。

## index.yml

`index.yml` 描述同目录下的 `AGENTS.md`,只允许以下字段:

| 字段 | 必填 | 类型 | 说明 |
|:---:|:---:|:---:|:---:|
| `title` | 是 | 字符串 | 文档标题,单行非空 |
| `description` | 是 | 数组 | 每项为语言到简介的映射,如 `- zh-CN: 简介`;语言标记不重复,简介单行非空。也兼容旧版单行字符串 |
| `tags` | 否 | 字符串数组或空 | 标签,每个元素单行非空且不重复;可省略或留空 |
| `url` | 否 | 字符串 | 省略时默认 `./AGENTS.md`;仅允许 `./AGENTS.md` 或带 `http`/`https` 协议的有效 URL,URL 路径的文件名必须严格为 `AGENTS.md` |
| `author` | 否 | 字符串 | 作者名称或主页 URL,单行非空;为 http/https URL 时索引渲染为链接 |

- 不允许未知字段与重复键。
- `title`、`description` 中的简介、`tags` 元素等文本字段必须是字符串;会被 YAML 解析为布尔、数字、日期或空值(null)的内容需加引号,例如 `title: "on"`。
- `url` 只做语法和文件名校验,不访问目标,也不校验文件内容。`./AGENTS.md` 之外的本地路径、非 http/https 协议、缺少主机名或文件名不是 `AGENTS.md` 的 URL 都会被拒绝。
- 字段或 URL 无效属于 `errors`,校验退出码为 1;结构问题属于 `warnings`,不会使校验失败。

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

脚本以 JSON 输出 `ok`、`checked_leaves`、`errors` 与 `warnings`;校验通过(包括仅有结构警告)退出码为 0,存在元信息错误为 1,缺少 PyYAML 为 2。`--base-ref <引用>` 只检查该 Git 引用到 `HEAD` 之间的 `src/` 变动;若变动命中 `scripts/`、`.github/workflows/` 或 `.github/scripts/`,则改为全量校验已有收录。CI 中渲染器把 `errors` 输出为错误注解,把 `warnings` 输出为 `::warning` 注解并写入任务摘要。

## 本地构建

```text
python scripts/build_skill.py --target repo
python scripts/build_skill.py --target package
```

`repo` 只重写 `SKILL.md` 索引,本地 `./AGENTS.md` 链接指向 `src/` 源文件;`package` 在 `agents-md-best-practices/md/` 生成副本,索引链接指向包内副本。`url` 为远程 http/https 地址时索引直接链接到该 URL。构建脚本不做完整收录校验:不合格的叶目录会被跳过并输出警告,不会阻断其他收录;缺少 `src/`、`SKILL.md` 缺少 `## 索引` 标题或写入失败时才整体失败。JSON 结果的 `warnings` 列出被跳过项,同时以 `::warning` 注解输出到控制台。

可修改的检查范围与命名约定见 [项目信息](../AGENTS.project.md) 与 `scripts/practices.py`。
