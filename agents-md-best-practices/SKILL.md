# agents-md-best-practices

收录遵守 [AGENTS.md 开放规范](https://github.com/agentsmd/agents.md) 的通用提示词工程最佳实践，供 Agent 在开发项目时加载使用。

## 使用方式

当用户需要加载某个 AGENTS.md 守则时，根据需求从下方索引中选择合适的文档，将对应 md 文件内容复制到项目根目录的 `AGENTS.md` 文件中，运行本地 Agent 后提示加载即可。

索引段落由 CI 根据 `src/` 自动生成: 本地 `./AGENTS.md` 条目在仓库视图链接源文件, 远程 `url` 条目在仓库视图链接来源 URL; 打包时从 `url` 获取远程 `AGENTS.md` 正文, 技能包视图统一链接 `md/` 副本。

## 索引

| 文档 | 一级分类 | 二级分类 | 作者 | 标签 | 简述 |
|:---:|:---:|:---:|:---:|:---:|:---:|
| [Agent开发时守则细则](../src/develop/general-methodology/JularDepick/AGENTS.md) | develop | general-methodology | [JularDepick](https://github.com/JularDepick) | git、文档、代码规范、前端、版本管理、通用 | zh-CN: 涵盖git规范、文档维护、代码规范、前端规范、版本管理等通用开发守则 |
