# sing-box 1.14 模板说明

本目录以 sing-box **1.14** 为目标版本，按设备性能与平台能力拆分为三套模板；同名 JavaScript 会将 Sub-Store 生成的节点注入 JSON 中预留的空策略组，因此裸 JSON 不是可直接运行的最终配置：

* `sing-box.json` + `sing-box.js`：面向 PC 桌面端（Windows / macOS），高性能、完整策略组与 1.14 进阶功能。
* `router.json` + `router.js`：面向 Linux / OpenWrt 软路由，启用内核态 `auto_redirect`、`bypass`、`exclude_mptcp` 与邻居解析（`find_neighbor`）。**部署前请务必将 `clash_api.secret` 与 `services[].secret` 中的占位值 `"change-me"` 替换为强密码。**
* `iphone.json` + `iphone.js`：面向 iOS / Apple 客户端，极致轻量、精简规则集、无后台测速、低内存与省电优先。

## 1.14 迁移与优化

* 顶层添加官方 `$schema`（`https://sing-box.sagernet.org/schema.json`），支持编辑器与新版客户端补全校验。
* DNS 缓存现在始终按传输名称隔离，因此不再配置已废弃的 `dns.independent_cache`；同时启用 1.14 新增的 `dns.optimistic: true`（乐观 DNS 缓存）、`dns.timeout: "5s"` 与 `experimental.cache_file.store_dns: true`（重启后持久化 DNS 缓存），降低长尾解析延迟。
* 远程规则集通过顶层 `http_clients` 中的 `direct` 客户端下载，并由 `route.default_http_client` 统一引用；不再使用已废弃的 `rule_set.download_detour`。同时为 1.14 原生 API 仪表板下载额外提供 `proxy` HTTP 客户端。
* 新增 `system`（`type: "local"`）DNS 服务器并结合 1.14 的 `preferred_by: "system"` 与 `.local` / `.lan` 后缀规则，避免局域网域名进入 FakeIP。
* `domestic` / `foreign` 改用 IP 形式 DoH（`223.5.5.5` / `8.8.8.8`），避免国内环境解析 `dns.google` 被污染。
* `apple_tvplus_domain`（`geosite/apple-tvplus.srs`，覆盖 `tv.apple.com` 及 `hls.itunes.apple.com` 等完整 Apple TV+ 流媒体域名）在 DNS 层经默认代理使用 `https://1.1.1.1` DoH（`cloudflare`）解析，在路由层通过 `resolve`（`cloudflare`）+ `🎯 全球直连` 走国内网络直连，避免大陆直连 `1.1.1.1` 丢包与劫持。
* **PC 端（`sing-box.json`）**：`tun.stack` 切换为 `system` 提升高带宽 UDP/QUIC 吞吐，`dns.cache_capacity` 提至 `8192`，开启 `route.find_process: true`；对未收录在域名规则集中的 `A`/`AAAA` 查询启用 1.14 的 `evaluate` + `match_response` + `respond`（配合 `cn_ip` 响应匹配精准识别冷门国内域名，已知海外域名仍直接 0ms 返回 FakeIP）；新增本机回环 `services` (`type: "api"`, `127.0.0.1:9091`) 启用官方 gRPC/gRPC-Web 仪表板与远程控制。
* **软路由（`router.json`）**：在 PC 端全部 1.14 进阶能力基础上，移除 `platform.http_proxy` 与 `find_process`，启用 `auto_redirect: true`、`exclude_mptcp: true` 与 `find_neighbor: true`；在 `sniff` 前完成 `port: 53` 劫持及私网 / ICMP / `Direct` / `Rule` 模式下 `cn_ip` 的内核态 `bypass` 预匹配，并在 DNS 层将 `bilibili_domain` 置于 `cn_domain` 之前返回 FakeIP，避免独立策略组被内核态旁路。`mixed`（`7890`）、`clash_api`（`9090`）与 `services` API（`9091`）监听 `0.0.0.0` 并开启 `access_control_allow_private_network: true` 与 `secret` 鉴权（请先替换 `"change-me"`）。
* **iPhone 端（`iphone.json`）**：`tun.stack` 切换为 `system` 规避 gVisor 在 iOS NetworkExtension 50 MiB 内存上限下的额外开销与发热；移除 iOS 未实现的 `strict_route` 与不必要的 `clash_api` 监听（SFI/SFM 原生渲染分组与模式切换）；`dns.cache_capacity` 调至 `2048`，规则集更新间隔放宽至 `3d`；精简冗余及桌面偏重分组与规则集（保留 15 个核心 `.srs` 规则集），同时保留 `platform.http_proxy` + 本地 `mixed` 与 `0` `urltest`。
* 其余通用优化（全协议 `sniff` 修复 BitTorrent 探测、FakeIP 域名 `HTTPS`/`SVCB` 返回空 `NOERROR`、`Global` 模式 DNS 隔离、`2001:2::/48` FakeIPv6、TUN `.1/30` 主机地址、`urltest` `3m`/`100ms` 调优，以及 JS 精确正则与空地区组裁剪）与 `1.13.x` 保持同步。

旧版本目录继续保留各目标版本支持的字段。例如，1.13 及更早版本不支持 `$schema`、`dns.optimistic`、`dns.timeout`、`preferred_by`、`evaluate` / `match_response` / `respond`、`find_neighbor`、`cache_file.store_dns`、`http_clients`、`route.default_http_client` 和 `services` API，因此不向旧版本套用这些 1.14 专属选项。

## 集成验证

可执行 `python3 ./scripts/check-templates.py`（亦由 `.github/workflows/check-templates.yml` 在针对 `main` 的推送与 PR 上自动执行），校验根目录 6 个副本的逐字节一致性、三端策略约束、`sing-box.js` / `router.js` / `iphone.js` 节点过滤与裁剪断言，以及 `sing-box 1.14.10` 的 `sing-box check`。
