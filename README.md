# sub-store-template

## sing-box 文档

仓库内置了可供开发者和 agent 离线检索的
[sing-box 官方文档快照](docs/sing-box/README.md)，并通过定时任务保持更新。

## 根目录模板

根目录的 `sing-box.js`、`sing-box.json`、`router.js`、`router.json`、`iphone.js` 和 `iphone.json` 是当前最高版本（目前为 `1.14.x`）目录中同名模板的副本，方便通过 jsDelivr 的固定根路径引用。例如：

```text
https://cdn.jsdelivr.net/gh/ANDYWANGTIANTIAN/sub-store-template@main/sing-box.json
https://cdn.jsdelivr.net/gh/ANDYWANGTIANTIAN/sub-store-template@main/router.json
https://cdn.jsdelivr.net/gh/ANDYWANGTIANTIAN/sub-store-template@main/iphone.json
```

* `sing-box`：面向 PC 桌面端（Windows / macOS），高性能与完整高级功能。
* `router`：面向 Linux / OpenWrt 软路由，启用内核态 `auto_redirect` + `bypass` 满血透明代理。部署前请务必修改 `router.json` 中的占位密钥 `"secret": "change-me"`。
* `iphone`：面向 iOS / Apple 客户端，极致轻量、精简、省电、低内存占用。

这里特意使用普通文件而不是符号链接：[jsDelivr 的 GitHub 端点代理 GitHub 文件内容](https://github.com/jsdelivr/jsdelivr/issues/18290#issuecomment-801978949)，不能像检出 Git 仓库后那样解析符号链接。新增更高版本目录时，请同步更新这六个根目录文件。


## 版本说明

* [sing-box 1.14 模板说明](1.14.x/README.md)
* [sing-box 1.13 模板与路由设计](1.13.x/README.md)

## 自动校验

仓库配置了 `.github/workflows/check-templates.yml` 工作流，在每次向 `main` 推送或发起 PR 时自动校验根目录同步、模板结构与策略约束、Sub-Store JS 分组与裁剪逻辑，以及所有版本目录对应的官方 `sing-box check`。

本地可执行以下命令复现：

```bash
python3 ./scripts/check-templates.py
```
