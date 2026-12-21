# Agent instructions

## sing-box reference

- The repository vendors the official sing-box documentation in
  `docs/sing-box/upstream/` (Fumadocs layout):
  - Simplified Chinese pages: `docs/sing-box/upstream/content/translations/**/*.zh-Hans.mdx`
    and `docs/sing-box/upstream/content/translations/changelog.zh-Hans.md`
  - English originals: `docs/sing-box/upstream/content/docs/**/*.mdx`
  - JSON Schema: `docs/sing-box/upstream/schema.json`
- Consult that snapshot before changing any sing-box template or answering
  questions about sing-box configuration. Start with the Simplified Chinese
  (`*.zh-Hans.mdx`) page when one exists, then check the English page if the
  translation is incomplete.
- `docs/sing-box/SOURCE` records the exact upstream commit. Do not edit files in
  `docs/sing-box/upstream/` by hand; run `scripts/update-sing-box-docs.sh`
  instead.
- Documentation can describe a newer sing-box release than a versioned template
  in this repository. Check `migration.zh-Hans.mdx` / `deprecated.zh-Hans.mdx`
  and the template's target version before applying an option.

## Template architecture & invariants

All templates target high performance within their platform constraints and are
organized into three device tiers:

- **`sing-box.{json,js}` (PC desktop — Windows / macOS)**
  - Full service selector groups and `urltest` auto-selection groups.
  - `tun.stack: "system"` on `1.11.x`–`1.14.x` (omitted on `1.15.x+` to use
    sing-tun's new self-written TCP/IP stack) and `dns.cache_capacity: 8192` on
    `1.11.x+`.
  - `1.14.x+` adds `route.find_process: true` (also enabled on `1.11.x`–`1.13.x`),
    dual-domestic DoH (`223.5.5.5` + `1.12.12.12`) `evaluate` / `race` /
    `match_response` / `respond` DNS splitting (`cn_ip` + `ip_is_private` +
    empty `AAAA` `NOERROR` to prevent FakeIPv6 hijacking of IPv4-only CN/LAN
    hosts, `1500ms` timeout, post-race `NXDOMAIN` `respond` on `Direct`/`cn`,
    0ms FakeIP for known overseas sets and `bilibili_domain`), LAN/system DNS
    (`preferred_by: "system"` and `.local`/`.lan`/`.home.arpa` with
    `disable_optimistic_cache: true`) ordered **before** `Global`/`Direct`,
    `port: 53` / `ip_is_private` / `icmp` ordered **before** `action: "sniff"`,
    unified DoH `default_domain_resolver`, `mixed-in`-scoped `resolve`
    (`route_only: true` on `1.15.x+`), smart regional defaults for `🧠 AI` /
    `🎵 TikTok` (`🇯🇵 日本自动`) and `🎭 Bahamut` (`🇨🇳 台湾自动`), a `proxy`
    HTTP client, and a loopback-only `services` API (`127.0.0.1:9091`).
  - Do **not** enable Linux-only `auto_redirect`, `multi_queue`, or
    `action: "bypass"` here, as they break Windows / macOS startup.
- **`router.{json,js}` (`1.13.x+` & root, Linux / OpenWrt soft-router)**
  - `tun.stack: "system"` on `1.13.x`–`1.14.x` (omitted on `1.15.x+` with
    `multi_queue: true`), `auto_redirect: true`, `exclude_mptcp: true`,
    `strict_route: true`, and no `tun.platform` block.
  - Pre-match kernel-level `bypass` rules must stay **before** `action: "sniff"`,
    and `port: 53` `hijack-dns` must stay **before** `ip_is_private` `bypass`.
  - Keep `bilibili_domain` routed to FakeIP (with `HTTPS`/`SVCB` empty
    `NOERROR`) **before** `cn_domain` in `dns.rules` so the Bilibili selector is
    not bypassed by `cn_ip` pre-match.
  - Listeners (`mixed: 7890`, `clash_api: 9090`, and `1.14.x+` `services` API
    `9091`) bind `0.0.0.0` with `access_control_allow_private_network: true` and
    placeholder `"secret": "change-me"`.
  - `1.14.x+` adds `route.find_neighbor: true`, `system.neighbor_domain: [".", ".lan", ".home.arpa"]`,
    and dual-domestic DoH `evaluate` / `race` / `match_response` / `respond` DNS
    splitting (with post-race `NXDOMAIN` `respond` and empty `AAAA` `NOERROR`).
    `1.15.x` additionally enables `multi_queue: true`, `resolve.route_only: true`,
    and `cache_file` write buffering. Do not backport newer-version fields to
    older directories.
- **`iphone.{json,js}` (`1.11.x+` & root, iOS / Apple mobile)**
  - Designed to stay lightweight, battery-efficient, and comfortably within the
    iOS NetworkExtension 50 MiB memory ceiling.
  - `tun.stack: "system"` on `1.11.x`–`1.14.x` (omitted on `1.15.x+`), omit
    `strict_route` (unimplemented on Apple NE), omit `experimental.clash_api`,
    zero `urltest` groups, `log.disabled: true`, `dns.cache_capacity: 2048`,
    `update_interval: "3d"`, `default_network_strategy: "fallback"` (`500ms`),
    slimmed core rule sets and groups, while keeping `platform.http_proxy` +
    local `mixed` (`127.0.0.1:7890`). `1.14.x+` reuses the already-loaded
    `cn_ip` rule set for zero-extra-RAM `evaluate` / `match_response` splitting
    (including empty `AAAA` `NOERROR` protection).

Shared invariants across templates:

- **Apple TV+**: Keep `apple_tvplus_domain` (`geosite-apple-tvplus` in older
  versions) resolved via `cloudflare` (`1.1.1.1` DoH detoured through the
  default proxy) and routed directly over the domestic network across all
  versions.
- **Root copies**: Root `sing-box.{json,js}`, `router.{json,js}`, and
  `iphone.{json,js}` must remain **regular files** (never symlinks, for
  jsDelivr) and stay byte-for-byte identical to the highest **stable**
  `<major>.<minor>.x` directory (currently `1.14.x`; prerelease preview
  directories like `1.15.x` do not replace root copies until GA).
- **Sub-Store JS scripts**: Keep airport info-node filtering, lookbehind-free
  strict-boundary region regexes, and empty region group pruning (do not let
  empty region groups silently fall back to `COMPATIBLE`).

## Validation

- Run `python3 ./scripts/check-templates.py` before committing or opening a PR,
  and ensure root sync, structural/policy audits, JS assertions, and all
  versioned `sing-box check` runs pass with zero warnings or errors.
- `.github/workflows/check-templates.yml` runs this script automatically on all
  pushes and pull requests to `main`.
- When adding a new `<major>.<minor>.x` directory, pin its stable patch version
  in `PINNED_VERSIONS` inside `scripts/check-templates.py` (or verify GitHub
  Releases auto-resolution) and sync the root template copies.
