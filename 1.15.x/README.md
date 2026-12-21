# sing-box 1.15 模板说明（Beta 预发布）

本目录面向即将发布的 sing-box **1.15**（当前校验基线为 `1.15.0-beta.4`），在完整继承 `1.14.x` 全部优化的基础上，率先启用 1.15 带来的协议栈、路由解析与缓存持久化红利。

> **版本提示**：在 sing-box `1.15.0` 正式版发布之前，仓库根目录的 6 个固定路径副本仍保持与当前最新稳定版 **`1.14.x`** 逐字节同步；待 `1.15.0` GA 后再将根目录切换至 `1.15.x`。

三套模板定位与 `1.14.x` 一致，需与同名 `.js` 脚本配对在 Sub-Store 中使用：

* `sing-box.json` + `sing-box.js`：PC 桌面端（Windows / macOS）。
* `router.json` + `router.js`：Linux / OpenWrt 软路由（**部署前请务必将占位密钥 `"secret": "change-me"` 替换为强密码**）。
* `iphone.json` + `iphone.js`：iOS / Apple 移动端。

## 1.15 新增与迁移优化

* **自研 `sing-tun` TCP/IP 协议栈（全三端）**：移除自 1.15.0 起已废弃的 `tun.stack` 字段，默认启用全新的 `sing-tun` 自研协议栈，在峰值吞吐、能效与内存占用上全面领先旧版 `system`/`gvisor`/`mixed`（对 iOS NetworkExtension 50 MiB 内存上限与软路由高吞吐尤为有益）。
* **软路由多核多队列（`router.json`）**：在 `tun` 入站启用 Linux 专属的 `multi_queue: true`（基于 `IFF_MULTI_QUEUE`，需配合新自研协议栈），让转发吞吐随多核 CPU 核心数扩展。
* **`resolve` 动作启用 `route_only: true`（全三端）**：对 `mixed-in` 的按需解析启用 1.15.0 新增的 `route_only: true`——仅使用解析出的 IP 匹配 `telegram_ip` / `google_ip` / `netflix_ip` / `cn_ip` 路由规则，同时向代理出站保留原始目标域名，确保远端代理侧就近 CDN 解析与基于域名的上游策略不受破坏。
* **缓存文件写缓冲（全三端）**：配置 1.15.0 新增的 `experimental.cache_file.buffer_size` 与 `flush_interval`（桌面端 `2MB` / `1m`、软路由 `2MB` / `5m`、iPhone `512KB` / `1m`），在同时开启 `store_fakeip` 与 `store_dns` 时显著减少磁盘随机写入与软路由闪存擦写损耗。
* **其余 1.14.x 核心特性完整保留**：包括统一 DoH `default_domain_resolver`（`domestic`）、PC/软路由双国内 DoH（AliDNS + DNSPod）并行 `race` 竞速与后置 `NXDOMAIN` 响应、`evaluate` `1500ms` 超时与 `cn_ip` / `ip_is_private` / 空 `AAAA` `NOERROR` 响应匹配、局域网/mDNS（`.local`/`.lan`/`.home.arpa` + `preferred_by: "system"`）优先于 `Global`/`Direct` 且禁用乐观缓存、`port: 53`/私网/ICMP 置于 `sniff` 之前、软路由 `neighbor_domain: [".", ".lan", ".home.arpa"]` + `find_neighbor: true`、iPhone 0 内存增量 `evaluate` 与 `default_network_strategy: "fallback"`（`500ms`）、AI/TikTok/Bahamut 智能地区默认值、`fc00::/7` 排除以及 `services` 原生 API 仪表板。
* **按需扩展提示**：1.15.0 另新增 `dns_search_domain`、`dns_server_address`、`gateway_mac_address` 规则项以及 `wireguard` / `tailscale-disco` 协议嗅探，适合有企业 VPN 分域或按网关 MAC 分流需求的用户在规则中自行按需追加。

## 集成验证

可执行 `python3 ./scripts/check-templates.py`，使用 `sing-box 1.15.0-beta.4` 对本目录全量/部分地区渲染结果执行 `sing-box check` 零警告校验。
