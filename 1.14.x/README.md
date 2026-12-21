# sing-box 1.14 模板说明

本目录以 sing-box **1.14** 为目标版本，按设备性能与平台能力拆分为三套模板；同名 JavaScript 会将 Sub-Store 生成的节点注入 JSON 中预留的空策略组，因此裸 JSON 不是可直接运行的最终配置：

* `sing-box.json` + `sing-box.js`：面向 PC 桌面端（Windows / macOS），高性能、完整策略组与 1.14 进阶功能。
* `router.json` + `router.js`：面向 Linux / OpenWrt 软路由，启用内核态 `auto_redirect`、`bypass`、`exclude_mptcp` 与邻居解析（`find_neighbor`）。**部署前请务必将 `clash_api.secret` 与 `services[].secret` 中的占位值 `"change-me"` 替换为强密码。**
* `iphone.json` + `iphone.js`：面向 iOS / Apple 客户端，极致轻量、精简规则集、无后台测速、低内存与省电优先。

## 1.14 迁移与优化

* 顶层添加官方 `$schema`（`https://sing-box.sagernet.org/schema.json`），支持编辑器与新版客户端补全校验。
* DNS 缓存现在始终按传输名称隔离，因此不再配置已废弃的 `dns.independent_cache`；同时启用 1.14 新增的 `dns.optimistic: true`（乐观 DNS 缓存）、`dns.timeout: "5s"` 与 `experimental.cache_file.store_dns: true`（重启后持久化 DNS 缓存），降低长尾解析延迟。
* `route.default_domain_resolver` 统一复用已有的加密 IP-DoH `domestic`（`https://223.5.5.5`），移除冗余的明文 UDP `local` 上游，避免节点与直连域名走明文 UDP 53 遭劫持，同时与 DNS 规则共享同一传输缓存与 `optimistic` / `store_dns` 持久化缓存。
* 远程规则集通过顶层 `http_clients` 中的 `direct` 客户端下载，并由 `route.default_http_client` 统一引用；不再使用已废弃的 `rule_set.download_detour`。同时为 1.14 原生 API 仪表板下载额外提供 `proxy` HTTP 客户端。
* 保留 `system`（`type: "local"`）DNS 服务器并结合 1.14 的 `preferred_by: "system"` 与 `.local` / `.lan` / `.home.arpa`（RFC 8375）后缀规则，且将其置于 `Global` / `Direct` 模式之前并设置 `disable_optimistic_cache: true`，确保任何 Clash 模式下局域网/mDNS/hosts/DHCP 域名均由本地实时解析且不返回过期缓存；软路由额外配置 `neighbor_domain: [".", ".lan", ".home.arpa"]`，直接通过 DHCP 租约/邻居表秒答局域网主机名。
* `domestic` / `domestic_backup` / `foreign` / `cloudflare` 全部采用 IP 形式 DoH（`223.5.5.5` / `1.12.12.12` / `8.8.8.8` / `1.1.1.1`），避免国内环境解析 DoH 域名本身被污染。
* `apple_tvplus_domain`（`geosite/apple-tvplus.srs`，覆盖 `tv.apple.com` 及 `hls.itunes.apple.com` 等完整 Apple TV+ 流媒体域名）在 DNS 层经默认代理使用 `https://1.1.1.1` DoH（`cloudflare`）解析，在路由层通过 `resolve`（`cloudflare`）+ `🎯 全球直连` 走国内网络直连，避免大陆直连 `1.1.1.1` 丢包与劫持。
* **路由预匹配与 `resolve` 收敛**：在三端路由中均将 `port: 53`（`hijack-dns`）、`ip_is_private: true` 与 `network: "icmp"` 置于 `action: "sniff"` 之前（软路由使用内核态 `bypass`），避免服务端先发包协议（LAN SSH/MySQL/Redis/SMTP 等）触发 300ms 嗅探超时卡顿，并免去 53 端口与 ICMP 的嗅探开销；`protocol: "dns"` 紧随 `sniff` 之后接管非标准端口 DNS。为 `tun` / `mixed` 入站显式标注 `tun-in` / `mixed-in`，并将兜底 IP 规则前的 `resolve` 动作限定为 `"inbound": "mixed-in"`；TUN 侧冷门国内/私网域名已由 DNS 阶段 `evaluate` + `match_response` 返回真实 IP，而冷门海外域名保留 FakeIP 原始域名直发远端代理，避免重复经代理查 `8.8.8.8` 以及破坏远端就近 CDN 解析。
* **防 IPv4-only 冷门域名 FakeIPv6 劫持（全三端）**：在未收录域名 `evaluate` 阶段新增对 `query_type: "AAAA"` 且响应为 `NOERROR` 无地址（`invert: true` + `ip_accept_any: true`）的竞速匹配，直接返回空 `NOERROR`（`predefined`），避免双栈系统下 Happy Eyeballs 优先连接 FakeIPv6 将冷门国内/私网 IPv4-only 站点误路由至代理，同时避免 `mixed-in` 的 `resolve` 对此类站点多发一次海外 `AAAA` 查询。
* **PC 端（`sing-box.json`）**：`tun.stack` 为 `system`（`route_exclude_address` 补齐 `fc00::/7`），`dns.cache_capacity` 为 `8192`，开启 `route.find_process: true`；对 `Direct` 模式、国内域名及未收录的 `A`/`AAAA` 查询启用 1.14 的双国内 DoH（AliDNS `223.5.5.5` + DNSPod `1.12.12.12`）并行 `evaluate` + `race` 竞速（`1500ms` 快速超时），`Direct` 与国内域名组在竞速后补齐非竞速 `NXDOMAIN` `respond` 防止主上游异常时回落重查卡顿，未收录域名响应匹配覆盖 `cn_ip`、`ip_is_private: true` 与空 `AAAA` `NOERROR`（已知海外域名与 `bilibili_domain` 直接 0ms 返回 FakeIP）；`🧠 AI` / `🎵 TikTok` 默认指向 `🇯🇵 日本自动`、`🎭 Bahamut` 默认指向 `🇨🇳 台湾自动`（缺失对应地区时 JS 自动裁剪并回退至 `🚀 默认代理`），避免开箱即命中香港节点遭地区封锁；新增本机回环 `services` (`type: "api"`, `127.0.0.1:9091`) 启用官方 gRPC/gRPC-Web 仪表板与远程控制。
* **软路由（`router.json`）**：在 PC 端全部 1.14 进阶能力（含双国内 DoH `race` 竞速、后置 `NXDOMAIN` 响应、空 `AAAA` `NOERROR` 保护与智能地区默认值）基础上，移除 `platform.http_proxy` 与 `find_process`，启用 `auto_redirect: true`、`exclude_mptcp: true`、`find_neighbor: true` 与 `system.neighbor_domain: [".", ".lan", ".home.arpa"]`；在 `sniff` 前完成 `port: 53` 劫持及私网 / ICMP / `Direct` / `Rule` 模式下 `cn_ip` 的内核态 `bypass` 预匹配，并在 DNS 层将 `bilibili_domain` 置于 `cn_domain` 之前返回 FakeIP，避免独立策略组被内核态旁路。`mixed`（`7890`）、`clash_api`（`9090`）与 `services` API（`9091`）监听 `0.0.0.0` 并开启 `access_control_allow_private_network: true` 与 `secret` 鉴权（请先替换 `"change-me"`）。
* **iPhone 端（`iphone.json`）**：`tun.stack` 为 `system` 规避 gVisor 在 iOS NetworkExtension 50 MiB 内存上限下的额外开销与发热；移除 iOS 未实现的 `strict_route` 与不必要的 `clash_api` 监听（SFI/SFM 原生渲染分组与模式切换）；`dns.cache_capacity` 调至 `2048`，规则集更新间隔放宽至 `3d`；复用已加载的 `cn_ip` 启用轻量单上游 `evaluate`（`1500ms`）+ `match_response`（`cn_ip` / `ip_is_private` / 空 `AAAA` `NOERROR`）实现 **0 额外规则集内存占用**的冷门国内域名本地直连分流；启用 `route.default_network_strategy: "fallback"`（`default_fallback_delay: "500ms"`）提升 Wi-Fi 与蜂窝网络切换体验，同时保留 `platform.http_proxy` + 本地 `mixed` 与 `0` `urltest`。
* 其余通用优化（全协议 `sniff` 修复 BitTorrent 探测、FakeIP 域名 `HTTPS`/`SVCB` 返回空 `NOERROR`、`Global` 模式 DNS 隔离、`2001:2::/48` FakeIPv6、TUN `.1/30` 主机地址与 `fc00::/7` 排除、`urltest` `3m`/`100ms` 调优，以及 JS 繁简体信息节点过滤、防 `吉隆坡` 误判狮城的精确正则与空地区组裁剪）与 `1.13.x` 保持同步。

旧版本目录继续保留各目标版本支持的字段。例如，1.13 及更早版本不支持 `$schema`、`dns.optimistic`、`dns.timeout`、`preferred_by`、`evaluate` / `race` / `match_response` / `respond`、`find_neighbor`、`neighbor_domain`、`cache_file.store_dns`、`http_clients`、`route.default_http_client` 和 `services` API，因此不向旧版本套用这些 1.14 专属选项。

## 集成验证

可执行 `python3 ./scripts/check-templates.py`（亦由 `.github/workflows/check-templates.yml` 在针对 `main` 的推送与 PR 上自动执行），校验根目录 6 个副本与最高稳定版（`1.14.x`）的逐字节一致性、三端策略约束、`sing-box.js` / `router.js` / `iphone.js` 节点过滤与裁剪断言，以及 `sing-box 1.14.10` 的 `sing-box check`。
