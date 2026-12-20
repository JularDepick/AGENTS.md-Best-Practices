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
- 叶目录必须包含 `AGENTS.md` 与 `index.yml`。可附带语言版本,文件名形如 `AGENTS_zh-CN.md`;语言段只使用字母、数字和连字符。
- 非叶层级只放目录与 `README.md`;叶目录不放子目录或其它文件。
- 技能包中副本的文件名由路径生成: `一级分类_二级分类_作者_原文件名`。例如 `develop_general-methodology_JularDepick_AGENTS.md`。

## index.yml

`index.yml` 描述同目录下的 `AGENTS.md`,只允许以下字段:

| 字段 | 必填 | 类型 | 说明 |
|:---:|:---:|:---:|:---:|
| `title` | 是 | 字符串 | 文档标题,单行非空 |
| `description` | 是 | 字符串 | 文档简介,单行非空,用于生成索引 |
| `tags` | 否 | 字符串数组 | 标签,每个元素单行非空且不重复 |

示例:

```yaml
title: Agent开发时守则细则
description: 涵盖git规范、文档维护、代码规范、前端规范、版本管理等通用开发守则
tags:
  - git
  - 文档
```

## 本地检查

安装依赖并在仓库根目录运行:

```text
python -m pip install -r scripts/requirements.txt
python scripts/check_src.py
```

脚本以 JSON 输出结果;`ok` 为 `false` 时退出码为 1,否则为 0。`--base-ref <引用>` 只检查该 Git 引用到 `HEAD` 之间的 `src/` 变动,与 PR 工作流的使用方式一致。

可修改的检查范围与命名约定见 [项目信息](../AGENTS.project.md) 与 `scripts/practices.py`。
