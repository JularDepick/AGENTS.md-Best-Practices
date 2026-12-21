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

- 每篇收录放在 `src/一级分类/二级分类/作者/` 的叶目录中,至少保留一个叶目录。
- 叶目录必须包含 `AGENTS.md` 与 `index.yml`。可附带语言版本,文件名形如 `AGENTS_zh-CN.md`;语言段只使用字母、数字和连字符。
- 非叶层级只放目录与 `README.md`;叶目录不放子目录或其它文件。
- 各级目录名不得包含控制字符或 Windows 非法字符,不得以空格或点结尾,也不得使用 `CON`、`NUL` 等保留设备名。
- `src/` 内不允许符号链接,包括目录、文档与 `index.yml`。
- 技能包中副本的文件名由路径生成: `一级分类_二级分类_作者_原文件名`。生成名按 Unicode NFC 规范化并忽略大小写后不得冲突。
- 每个 `AGENTS_<语言>.md` 都会在索引中单独成行,链接文本在标题后附加语言标记,例如 `标题 (zh-CN)`。

## index.yml

`index.yml` 描述同目录下的 `AGENTS.md`,只允许以下字段:

| 字段 | 必填 | 类型 | 说明 |
|:---:|:---:|:---:|:---:|
| `title` | 是 | 字符串 | 文档标题,单行非空 |
| `description` | 是 | 字符串 | 文档简介,单行非空,用于生成索引 |
| `tags` | 否 | 字符串数组或空 | 标签,每个元素单行非空且不重复;可省略或留空 |

- 不允许未知字段与重复键。
- 字段值必须是字符串;会被 YAML 解析为布尔、数字、日期或空值(null)的内容需加引号,例如 `title: "on"`。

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

脚本以 JSON 输出结果;校验通过退出码为 0,校验不通过为 1,缺少 PyYAML 为 2。`--base-ref <引用>` 只检查该 Git 引用到 `HEAD` 之间的 `src/` 变动;若变动命中 `scripts/`、`.github/workflows/` 或 `.github/scripts/`,则改为全量校验已有收录。

## 本地构建

```text
python scripts/build_skill.py --target repo
python scripts/build_skill.py --target package
```

`repo` 只重写 `SKILL.md` 索引,链接指向 `src/` 源文件,适合回写仓库;`package` 在 `agents-md-best-practices/md/` 生成副本,索引链接指向包内副本。构建脚本不做完整收录校验,但会在缺少必需文件、索引字段无效、链接目标冲突、`src/` 内存在符号链接或目录名不可移植、写入失败时报错且不返回成功。

可修改的检查范围与命名约定见 [项目信息](../AGENTS.project.md) 与 `scripts/practices.py`。
