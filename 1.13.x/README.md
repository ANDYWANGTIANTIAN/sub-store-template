# sing-box 1.13 模板设计

本目录以 sing-box **1.13** 为唯一目标版本，按设备拆分为三套模板：`sing-box.json` 面向 PC 桌面端（Windows / macOS，高性能与地区自动测速组），`router.json` 面向 Linux / OpenWrt 软路由（启用 `auto_redirect` + `bypass` + `exclude_mptcp`；部署前请修改占位 `"secret": "change-me"`），`iphone.json` 面向 Apple 客户端（轻量化、省电、精简手动组）。同名 JavaScript 会把 Sub-Store 产出的节点注入空策略组。裸 JSON 中的空策略组因此不是可独立运行的最终配置。

## 路由流水线

规则按以下顺序执行，越靠前优先级越高：

1. **预匹配、协议识别与 DNS 劫持**：先于 `sniff` 直接处理 `port: 53`（`hijack-dns`）、`ip_is_private: true` 与 `network: "icmp"`（消除服务端先发包协议的 300ms 嗅探超时卡顿与不必要嗅探开销）；随后执行默认全协议 `sniff`（包含 `bittorrent`、`http`、`tls`、`quic`、`dns` 等），再用 `protocol: "dns"` 接管非标准端口 DNS。规则动作替代了 1.13 已移除的旧 `dns` 特殊出站和旧入站探测字段。
2. **基础安全边界**：BitTorrent 紧随 `sniff` 之后直连；私有地址与 1.13 新支持的 `icmp` 已在预匹配阶段直连。
3. **用户模式与 Apple TV+ 策略**：Clash `Global` / `Direct` 模式优先接管；在 `Rule` 模式下，`apple_tvplus_domain`（`geosite/apple-tvplus.srs`，覆盖 `tv.apple.com` 及 `hls.itunes.apple.com` 等视频流域名）先经代理使用 `1.1.1.1` DoH（`cloudflare`）执行 `resolve`，再显式走“🎯 全球直连”，确保在 TUN 与混合代理入站下均通过抗劫持的 `1.1.1.1` DoH 获取近源 CDN IP 并走国内网络直连。
4. **域名优先分流**：广告直接拒绝；流媒体、AI、开发、支付等服务进入独立选择器（AI/TikTok 默认日本自动、Bahamut 默认台湾自动，缺区时 JS 自动回退至默认代理）；Steam 中国区优先直连；其后依次处理非中国域名和中国域名。域名命中后不必等待 DNS，既快又能避免仅凭 CDN IP 误判。
5. **按需解析与 IP 兜底**：`resolve` 动作限定在 `mixed-in` 入站执行，随后匹配 Telegram、Google、Netflix 和中国 IP；TUN 侧冷门国内/私网域名已由 DNS 层过滤直连，冷门海外域名保留原始域名交给“漏网之鱼”远端解析。

> 软路由模板 `router.json` 在上述 `sniff` 步骤之前额外插入了 `port: 53` 的 `hijack-dns` 以及 `ip_is_private`、`icmp`、`Direct` 模式、`Rule` 模式下 `cn_ip` 的内核态 `bypass` 预匹配，让直连流量绕过用户态转发；同时在 DNS 层将 `bilibili_domain` 置于 `cn_domain` 之前返回 FakeIP，避免独立策略组被 `cn_ip` 预匹配旁路。

没有继续沿用“禁用全部 QUIC/UDP 443”的规则：现代代理可以承载 UDP，强制回退 TCP 会损失 HTTP/3 能力。也移除了 TUN 层的中国 IP 排除；否则数据包会在进入 sing-box 路由器之前被内核旁路，使服务选择器和 Global 模式无法接管。TUN 接口使用标准主机地址（`172.19.0.1/30`、`fdfe:dcba:9876::1/126`）、在 `route_exclude_address` 中补充 IPv6 私网 `fc00::/7`，桌面与软路由启用 `strict_route`（防止 Windows 多宿主 DNS 泄漏并使 Linux 下的 ICMP 路由生效；若与 VirtualBox 等虚拟网卡冲突，可按需关闭）；桌面端同时开启 `route.find_process: true`，iPhone 端启用 `default_network_strategy: "fallback"`（`500ms`）提升移动网络切换体验。

## DNS 设计

* `domestic`（`https://223.5.5.5`）兼任 `route.default_domain_resolver`，避免出站域名解析走明文 UDP 53；`system`（`type: local`）负责 `.local` / `.lan` / `.home.arpa` 局域网域名解析，并置于 `Global` / `Direct` 模式之前，确保任意模式下局域网域名均正常解析。
* `domestic`（`https://223.5.5.5`）和 `foreign`（`https://8.8.8.8`，经默认代理）均直接使用 IP 形式 DoH，避免在国内直连解析 `dns.google` 时遭遇 DNS 污染。
* `apple_tvplus_domain`（`geosite/apple-tvplus.srs`）路由至 `cloudflare`（经默认代理的 `https://1.1.1.1` DoH），规避大陆直连 `1.1.1.1` 的 UDP 53 劫持与丢包；实际视频与连接在路由层走“🎯 全球直连”。
* `Global` 模式在 DNS 层接管非局域网查询，A/AAAA 走 FakeIP、非地址记录走 `foreign`，避免切到全局模式后国内域名仍泄露至国内 DNS。
* `bilibili_domain` 在桌面与软路由的 DNS 层均置于 `cn_domain` 前走 FakeIP，确保切港台节点时由代理端远端解析；其余中国域名与 Steam 中国区域名由 `domestic` 解析并返回真实 IP，保留完整 `HTTPS`/`SVCB` 记录。
* 其余域名的 `HTTPS`/`SVCB` 查询返回空 `NOERROR`（`predefined`），防止 Safari / WebKit 通过 `ipv4hint`/`ipv6hint` 绕过 FakeIP；已知海外规则集直接 0ms 返回 FakeIP（IPv6 网段 `2001:2::/48`）；未收录域名经 1.13 支持的地址筛选规则（`A` 严格匹配 `cn_ip`、`AAAA` 启用 `rule_set_ip_cidr_accept_empty: true` 防止 IPv4-only 国内站点被 FakeIPv6 劫持，外加 `ip_is_private` + `cache_file.store_rdrc: true`）优先识别冷门国内与私网地址，其余走 FakeIP，非地址记录经 `foreign` 解析。
* 广告域名在 DNS 和连接路由两层拒绝；`independent_cache` 隔离不同上游。PC / 软路由 DNS 缓存容量设为 `8192`，iPhone 设为 `2048`。

## 规则集与更新

规则集统一使用 MetaCubeX `meta-rules-dat` 的 sing-box 二进制规则，按服务拆分（PC / 软路由 24 个每天更新，iPhone 精简至 15 个核心规则集且每 3 天更新）。下载走直连，启动阶段不依赖尚未可用的代理选择器。模板只使用 `rule_set`，不使用已废弃的 `geoip` / `geosite` 配置字段。

## 1.13 能力与兼容边界

模板采用结构化 DNS 服务器、规则动作（`sniff`、`hijack-dns`、`resolve`、`reject`）、远程二进制规则集、`tun.stack: "system"` 以及 ICMP 路由。`sing-box.json` 面向 Windows / macOS / 通用客户端，不启用仅 Linux 可用的 `auto_redirect` / `bypass`；Linux / OpenWrt 软路由请直接使用 `router.json`（已启用 `auto_redirect: true`、`exclude_mptcp: true` 与 `sniff` 前的内核态 `bypass` 预匹配，并在 DNS 层将 `bilibili_domain` 置于 `cn_domain` 之前返回 FakeIP）。`iphone.json` 移除了 iOS 未实现的 `strict_route` 与不必要的 `clash_api` 监听，并精简了桌面偏重的服务组与规则集。

## 集成验证

模板不以裸 JSON 的占位状态冒充验证结果。维护时使用 Sub-Store 注入脚本把测试节点（含易误匹配地区名与机场信息节点）渲染成最终配置，再交给对应版本的 `sing-box check` 校验：

1. 校验 `sing-box.js`、`router.js` 与 `iphone.js` 正确过滤机场信息节点、按精确边界匹配各地区分组，并在缺少某地区节点时自动裁剪空地区组（不静默回退为 `direct`）。
2. 使用 sing-box `1.13.21` 对全量地区与部分地区两套渲染产物执行 `sing-box check`，确认零错误、零警告（可通过 `python3 ./scripts/check-templates.py` 本地复现，并由 `.github/workflows/check-templates.yml` 自动运行）。
3. 此前实测确认 MetaCubeX 当前不发布 `geoip/apple.srs`，所有模板均不引用该规则集；Apple 流量按 `apple_tvplus_domain`（经代理 `1.1.1.1` DoH 解析 + 国内直连）、`apple-intelligence`（AI 分组）和普通 Apple 域名分层处理。
