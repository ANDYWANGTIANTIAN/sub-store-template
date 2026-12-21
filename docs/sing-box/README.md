# sing-box 官方文档快照

这里保存了 [SagerNet/sing-box.sagernet.org](https://github.com/SagerNet/sing-box.sagernet.org)（sing-box 官方文档仓库）以及其固定版本 [SagerNet/sing-box](https://github.com/SagerNet/sing-box) 中 `docs/schema.json` 的本地快照，目的是让开发者和无法联网的 agent 能直接搜索、阅读 sing-box 的配置文档。

## 使用方式

- 文档入口（简体中文）：[`upstream/content/translations/index.zh-Hans.mdx`](upstream/content/translations/index.zh-Hans.mdx)（英文原版：[`upstream/content/docs/index.mdx`](upstream/content/docs/index.mdx)）
- 配置文档：[`upstream/content/translations/configuration/`](upstream/content/translations/configuration/)
- 迁移指南：[`upstream/content/translations/migration.zh-Hans.mdx`](upstream/content/translations/migration.zh-Hans.mdx)
- 废弃功能：[`upstream/content/translations/deprecated.zh-Hans.mdx`](upstream/content/translations/deprecated.zh-Hans.mdx)
- 变更日志：[`upstream/content/translations/changelog.zh-Hans.md`](upstream/content/translations/changelog.zh-Hans.md)
- JSON Schema：[`upstream/schema.json`](upstream/schema.json)
- 上游版本：[`SOURCE`](SOURCE)

例如，可以使用以下命令快速检索配置项：

```sh
rg 'auto_redirect' docs/sing-box/upstream/content/translations
```

## 更新方式

在仓库根目录执行：

```sh
./scripts/update-sing-box-docs.sh
```

脚本会从官方独立的文档仓库 `SagerNet/sing-box.sagernet.org` 浅克隆文档内容，并按其子模块记录的 commit 通过 sparse checkout 拉取 `SagerNet/sing-box` 中的 `docs/schema.json`，同时同步上游许可证及准确的 commit SHA。`.github/workflows/update-sing-box-docs.yml` 也会定期运行此脚本；有变更时自动提交到当前默认分支。

`upstream/` 是生成的第三方内容，请勿手动修改。快照遵循上游项目许可证，
许可证副本位于 [`LICENSE`](LICENSE)。
