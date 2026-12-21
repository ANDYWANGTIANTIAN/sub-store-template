# sub-store-template

面向 [Sub-Store](https://github.com/sub-store-org/Sub-Store) 的多版本 `sing-box` JSON + JS 配置模板仓库，按设备性能与平台能力拆分为三端定位，并在各版本目录内严格遵循对应版本的官方配置规范。

## 模板定位（三端分层）

无论桌面端还是移动端，基础配置均以**高性能**为原则设计；三套模板各自针对运行环境做了取舍：

| 模板 | 目标设备 | 设计定位与关键特性 |
| --- | --- | --- |
| `sing-box.json` + `sing-box.js` | PC 桌面端（Windows / macOS） | 高性能与完整功能：17 个服务策略组 + 6 个 `urltest` 自动测速（AI/TikTok 默认日本自动、Bahamut 默认台湾自动，缺区自动回退）、`tun.stack: "system"`（`1.11–1.14`；`1.15.x` 启用全新自研 `sing-tun` 协议栈）、`dns.cache_capacity: 8192`（1.11+）、`route.find_process: true`、Zashboard 面板；`1.14.x+` 启用双国内 DoH（AliDNS + DNSPod）并行 `evaluate` + `race` 竞速分流（含后置 `NXDOMAIN` 响应与空 `AAAA` `NOERROR` 防 FakeIPv6 劫持）、局域网 DNS 优先于 `Global`/`Direct` 且禁用乐观缓存、`port: 53`/私网/ICMP 置于 `sniff` 之前、`mixed-in` 范围收敛 `resolve`（`1.15.x` 启用 `route_only: true`）、`proxy` HTTP 客户端及回环 `services` API（`127.0.0.1:9091`）。不启用仅 Linux 支持的 `auto_redirect` / `bypass`。 |
| `router.json` + `router.js` | Linux / OpenWrt 软路由（1.13+） | 满血透明代理：启用 `auto_redirect: true`、`exclude_mptcp: true`、`strict_route: true` 与 `sniff` 前的内核态 `bypass` 预匹配（`port: 53` 劫持优先于私网旁路，`bilibili_domain` 在 DNS 层优先返回 FakeIP）；监听 `0.0.0.0` 并开启 `access_control_allow_private_network: true`；`1.14.x+` 启用双国内 DoH 竞速（含 `NXDOMAIN` 响应与空 `AAAA` 保护）、`find_neighbor: true`、`system.neighbor_domain: [".", ".lan", ".home.arpa"]` 与 `services` API（`0.0.0.0:9091`）；`1.15.x` 启用自研 `sing-tun` 协议栈、`multi_queue: true` 与 `cache_file` 写缓冲保护闪存。**部署前请务必将占位密钥 `"secret": "change-me"` 替换为强密码。** |
| `iphone.json` + `iphone.js` | iOS / Apple 移动端（1.11+） | 极致轻量、精简、省电、低内存（适配 iOS NetworkExtension 50 MiB 上限）：`1.11–1.14` 使用 `tun.stack: "system"`（`1.15.x` 启用自研 `sing-tun` 协议栈）、移除 iOS 未实现的 `strict_route` 与不必要的 `clash_api`、零 `urltest` 后台测速、`log.disabled: true`、`dns.cache_capacity: 2048`、规则集 `update_interval: "3d"`、启用移动网络 `default_network_strategy: "fallback"`（`500ms`）；`1.14.x+` 复用已有 `cn_ip` 实现 0 额外内存的 `evaluate` 本地分流（含空 `AAAA` `NOERROR` 保护），同时保留 `platform.http_proxy` + 本地 `mixed`（`127.0.0.1:7890`）。 |

## 根目录模板与引用方式

根目录的 `sing-box.js`、`sing-box.json`、`router.js`、`router.json`、`iphone.js` 和 `iphone.json` 是当前最高**稳定版本**（目前为 `1.14.x`）目录中同名模板的副本，方便通过 jsDelivr 的固定根路径引用：

```text
https://cdn.jsdelivr.net/gh/ANDYWANGTIANTIAN/sub-store-template@main/sing-box.json
https://cdn.jsdelivr.net/gh/ANDYWANGTIANTIAN/sub-store-template@main/router.json
https://cdn.jsdelivr.net/gh/ANDYWANGTIANTIAN/sub-store-template@main/iphone.json
```

在 Sub-Store 中使用时，请将对应的 `.json` 模板与**同名 `.js` 脚本**配对使用：裸 JSON 中的地区策略组为空占位，需要由配套 JS 注入节点、过滤机场信息节点并自动裁剪无节点的空地区组。

这里特意使用普通文件而不是符号链接：[jsDelivr 的 GitHub 端点代理 GitHub 文件内容](https://github.com/jsdelivr/jsdelivr/issues/18290#issuecomment-801978949)，不能像检出 Git 仓库后那样解析符号链接。新增更高稳定版本目录时，请同步更新这六个根目录文件（预发布目录如 `1.15.x` 在正式版发布前不同步至根目录）。

## 版本目录总览

| 目录 | 包含模板 | 目标版本要点与说明文档 |
| --- | --- | --- |
| `1.15.x/` | `sing-box`、`router`、`iphone`（各含 `.json` + `.js`） | **Beta 尝鲜**（`1.15.0-beta.4`）：移除 `tun.stack` 启用自研 `sing-tun` 协议栈、软路由 `multi_queue: true`、`resolve.route_only: true`、`cache_file` 写缓冲（`buffer_size` / `flush_interval`）。[查看说明](1.15.x/README.md) |
| `1.14.x/` | `sing-box`、`router`、`iphone`（各含 `.json` + `.js`） | **最新稳定版**（根目录同步源）：`$schema`、`optimistic`、`timeout: "5s"`、`store_dns`、双国内 DoH `evaluate`+`race` 竞速（含 `NXDOMAIN` 与空 `AAAA` `NOERROR`）、`preferred_by: "system"`、`neighbor_domain`、`find_neighbor`、`http_clients`、`services` API。[查看说明](1.14.x/README.md) |
| `1.13.x/` | `sing-box`、`router`、`iphone`（各含 `.json` + `.js`） | 结构化 DNS、全协议 `sniff`、`icmp` 路由、DNS `cn_ip`+`store_rdrc` 分流、软路由 `auto_redirect`+`bypass`。[查看说明](1.13.x/README.md) |
| `1.12.x/` | `sing-box`、`iphone`（各含 `.json` + `.js`） | 新版 DNS 服务器格式、`predefined` 空 `NOERROR`、`default_domain_resolver`（DoH）、`store_rdrc` 与 `mixed-in` `resolve`。 |
| `1.11.x/` | `sing-box`、`iphone`（各含 `.json` + `.js`） | 规则动作迁移（`sniff`、`hijack-dns`、`resolve`）、`cache_capacity`、`rcode://success`、`store_rdrc`。 |
| `1.10.x/` | `sing-box`（`.json` + `.js`） | 传统 DNS 配置与 `tun.address` 合并格式、`stack: "system"`、`strict_route` 与私网排除。 |
| `1.9.x/` | `sing-box.json`、`sing-box-resolve.json` | 兼容旧版 1.9 核心（无配套 JS，需在客户端/Sub-Store 自行注入节点）。 |

## 核心路由与 DNS 策略

* **Apple TV+ 策略（全版本）**：使用完整域名集 `geosite/apple-tvplus.srs`，DNS 层经默认代理走 `https://1.1.1.1` DoH（`cloudflare`）获取抗劫持的近源 CDN IP，路由层走国内直连（`🎯 全球直连` / `direct`）。
* **防污染、加密引导与 FakeIP 隔离**：`default_domain_resolver` 直接复用 IP 形式 DoH（`223.5.5.5`）避免明文 UDP 53 泄露并共享传输缓存；`foreign` / `cloudflare` 同样采用 IP 形式 DoH；局域网/mDNS/hosts 规则（`.local` / `.lan` / `.home.arpa` 与 `preferred_by: "system"`）优先于 `Global` / `Direct` 模式且在 `1.14+` 关闭乐观缓存；`Global` 模式在 DNS 层优先接管防泄露；FakeIP 域名（含 `2001:2::/48` IPv6 网段）的 `HTTPS`/`SVCB` 返回空 `NOERROR`；路由层 `port: 53` / 私网 / ICMP 优先于 `sniff` 消除服务端先发包卡顿，`resolve` 仅作用于 `mixed-in`（`1.15.x` 加 `route_only: true`）；`1.14.x+` 的 PC / 软路由通过双国内 DoH（AliDNS + DNSPod）并行 `evaluate` + `race` 竞速压低长尾延迟，响应匹配覆盖 `cn_ip`、`ip_is_private` 与空 `AAAA` `NOERROR`（防止 IPv4-only 国内/私网站点被 FakeIPv6 劫持）。
* **Sub-Store JS 脚本**：内置繁简体机场信息节点过滤、无后行断言的严格边界地区正则（避免 `US-Network`、`Russia`、`Australia`、`HK Plus`、`新北`、`吉隆坡` 等误判，并覆盖 `HKT`/`東京`/`台北`/`新北`/`高雄`/`彰化` 等常见命名），并在缺少某地区节点时自动裁剪空地区组。

## sing-box 文档快照

仓库内置了可供开发者和 agent 离线检索的 [sing-box 官方文档快照](docs/sing-box/README.md)，并通过 `.github/workflows/update-sing-box-docs.yml` 定时保持更新。

## 自动校验

仓库配置了 `.github/workflows/check-templates.yml` 工作流，在每次向 `main` 推送或发起 PR 时自动校验：

1. 根目录 6 个模板文件与最高**稳定版本**目录（当前 `1.14.x`）逐字节一致且为普通文件。
2. 所有 JSON 的合法性、`rule_set` / 出站引用闭环以及 `sing-box` / `router` / `iphone` 三端策略约束（含 `1.15.x` 自研协议栈、`multi_queue`、`route_only`）。
3. 所有 `.js` 脚本的信息节点过滤、边界正则分类与空地区组裁剪断言。
4. 使用各版本目录对应的官方 `sing-box` 二进制执行 `sing-box check`（要求退出码为 `0` 且无警告）。

本地可执行以下命令复现：

```bash
python3 ./scripts/check-templates.py
```
