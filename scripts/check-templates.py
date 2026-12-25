#!/usr/bin/env python3
"""Validate all versioned and root sing-box templates and Sub-Store JS scripts.

Runs:
1. Root template sync check against the highest `<major>.<minor>.x` directory.
2. JSON syntax, rule_set / outbound reference integrity, and device-tier policy audit.
3. Sub-Store JS rendering tests (info-node filtering, edge-case regex classification,
   and empty region group pruning).
4. Official `sing-box check` using the matching version binary (auto-downloaded if absent).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent

PINNED_VERSIONS: dict[str, str] = {
    "1.9": "1.9.7",
    "1.10": "1.10.7",
    "1.11": "1.11.15",
    "1.12": "1.12.24",
    "1.13": "1.13.21",
    "1.14": "1.14.10",
    "1.15": "1.15.0-beta.4",
}

VERSION_DIR_RE = re.compile(r"^(\d+)\.(\d+)\.x$")
STABLE_TAG_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")

INFO_NODE_TAGS = {"剩余流量：100GB", "官网：example.com", "剩餘流量：50GB"}

FULL_PROXIES: list[dict[str, Any]] = [
    {"tag": "剩余流量：100GB", "type": "shadowsocks", "server": "1.1.1.1", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "官网：example.com", "type": "shadowsocks", "server": "1.1.1.11", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "剩餘流量：50GB", "type": "shadowsocks", "server": "1.1.1.12", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "香港 HK 01", "type": "shadowsocks", "server": "1.1.1.2", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "HKT 01", "type": "shadowsocks", "server": "1.1.1.13", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "台湾 TW 01", "type": "shadowsocks", "server": "1.1.1.3", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "日本 JP Tokyo 01", "type": "shadowsocks", "server": "1.1.1.4", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "東京 02", "type": "shadowsocks", "server": "1.1.1.14", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "SG Plus 新加坡 01", "type": "shadowsocks", "server": "1.1.1.5", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "吉隆坡 MY 01", "type": "shadowsocks", "server": "1.1.1.15", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "US-Network 美国 01", "type": "shadowsocks", "server": "1.1.1.6", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "Russia RU 01", "type": "shadowsocks", "server": "1.1.1.7", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "Australia AU 01", "type": "shadowsocks", "server": "1.1.1.8", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "HK Plus 02", "type": "shadowsocks", "server": "1.1.1.9", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "新北 01", "type": "shadowsocks", "server": "1.1.1.10", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
]

PARTIAL_PROXIES: list[dict[str, Any]] = [
    {"tag": "香港 HK 01", "type": "shadowsocks", "server": "1.1.1.2", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
    {"tag": "日本 JP 01", "type": "shadowsocks", "server": "1.1.1.4", "server_port": 443, "method": "aes-256-gcm", "password": "pw"},
]


def discover_version_dirs() -> list[tuple[str, Path]]:
    found: list[tuple[tuple[int, int], str, Path]] = []
    for entry in ROOT.iterdir():
        if not entry.is_dir():
            continue
        m = VERSION_DIR_RE.match(entry.name)
        if m:
            maj, minor = int(m.group(1)), int(m.group(2))
            found.append(((maj, minor), f"{maj}.{minor}", entry))
    found.sort(key=lambda item: item[0])
    return [(ver, path) for _, ver, path in found]


def github_headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "sub-store-template-checker",
    }
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def resolve_full_version(minor_ver: str) -> str:
    if minor_ver in PINNED_VERSIONS:
        return PINNED_VERSIONS[minor_ver]

    req = urllib.request.Request(
        "https://api.github.com/repos/SagerNet/sing-box/releases?per_page=100",
        headers=github_headers(),
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        releases = json.loads(resp.read().decode("utf-8"))

    target_maj, target_min = map(int, minor_ver.split("."))
    best: tuple[int, str] | None = None
    for rel in releases:
        if rel.get("prerelease") or rel.get("draft"):
            continue
        tag = rel.get("tag_name", "")
        m = STABLE_TAG_RE.match(tag)
        if not m:
            continue
        maj, minor, patch = map(int, m.groups())
        if (maj, minor) == (target_maj, target_min):
            if best is None or patch > best[0]:
                best = (patch, f"{maj}.{minor}.{patch}")

    if best is None:
        raise RuntimeError(f"Could not find a stable sing-box release for {minor_ver}.x")
    return best[1]


def ensure_sing_box_binary(minor_ver: str, bins_dir: Path) -> Path:
    full_ver = resolve_full_version(minor_ver)
    candidates = [
        bins_dir / full_ver / "sing-box",
        bins_dir / minor_ver / "sing-box",
    ]
    for cand in candidates:
        if cand.is_file() and os.access(cand, os.X_OK):
            return cand

    dest_dir = bins_dir / full_ver
    dest_bin = dest_dir / "sing-box"
    dest_dir.mkdir(parents=True, exist_ok=True)

    url = (
        f"https://github.com/SagerNet/sing-box/releases/download/"
        f"v{full_ver}/sing-box-{full_ver}-linux-amd64.tar.gz"
    )
    print(f"Downloading sing-box v{full_ver} from {url} ...")
    with tempfile.TemporaryDirectory() as tmp:
        archive_path = Path(tmp) / "sing-box.tar.gz"
        req = urllib.request.Request(url, headers={"User-Agent": "sub-store-template-checker"})
        with urllib.request.urlopen(req, timeout=120) as resp, open(archive_path, "wb") as out:
            shutil.copyfileobj(resp, out)

        with tarfile.open(archive_path, "r:gz") as tf:
            member = next(
                (m for m in tf.getmembers() if m.isfile() and Path(m.name).name == "sing-box"),
                None,
            )
            if member is None:
                raise RuntimeError(f"sing-box binary not found in archive for v{full_ver}")
            extracted = tf.extractfile(member)
            if extracted is None:
                raise RuntimeError(f"Failed to extract sing-box binary for v{full_ver}")
            with open(dest_bin, "wb") as out:
                shutil.copyfileobj(extracted, out)

    dest_bin.chmod(0o755)
    return dest_bin


def check_root_sync(highest_dir: Path) -> list[str]:
    errors: list[str] = []
    synced_files = sorted(
        p for p in highest_dir.iterdir()
        if p.is_file() and p.suffix in (".json", ".js")
    )
    for vp in synced_files:
        rp = ROOT / vp.name
        if not rp.exists():
            errors.append(f"Root copy missing for {highest_dir.name}/{vp.name}")
            continue
        if rp.is_symlink():
            errors.append(f"Root {vp.name} must be a regular file, not a symlink")
            continue
        if rp.read_bytes() != vp.read_bytes():
            errors.append(f"Root {vp.name} differs byte-for-byte from {highest_dir.name}/{vp.name}")
    return errors


def collect_rule_set_refs(obj: Any) -> set[str]:
    refs: set[str] = set()
    if isinstance(obj, dict):
        if "rule_set" in obj:
            val = obj["rule_set"]
            if isinstance(val, str):
                refs.add(val)
            elif isinstance(val, list):
                refs.update(x for x in val if isinstance(x, str))
        for val in obj.values():
            refs.update(collect_rule_set_refs(val))
    elif isinstance(obj, list):
        for item in obj:
            refs.update(collect_rule_set_refs(item))
    return refs


def collect_rule_outbounds(obj: Any) -> set[str]:
    refs: set[str] = set()
    if isinstance(obj, dict):
        if "outbound" in obj and isinstance(obj["outbound"], str):
            refs.add(obj["outbound"])
        for val in obj.values():
            refs.update(collect_rule_outbounds(val))
    elif isinstance(obj, list):
        for item in obj:
            refs.update(collect_rule_outbounds(item))
    return refs


def audit_template(rel: str, minor_ver: str, name: str, data: dict[str, Any]) -> list[str]:
    errors: list[str] = []

    # Rule-set integrity
    defs = {r["tag"] for r in data.get("route", {}).get("rule_set", []) if isinstance(r, dict) and "tag" in r}
    refs = collect_rule_set_refs(data.get("dns", {})) | collect_rule_set_refs(data.get("route", {}).get("rules", []))
    missing_rs = sorted(refs - defs)
    unused_rs = sorted(defs - refs)
    if missing_rs:
        errors.append(f"{rel}: missing rule_set definitions: {missing_rs}")
    if unused_rs:
        errors.append(f"{rel}: unused rule_set definitions: {unused_rs}")

    # Outbound integrity
    outbounds = data.get("outbounds", [])
    out_by_tag = {o["tag"]: o for o in outbounds if isinstance(o, dict) and "tag" in o}
    out_tags = set(out_by_tag.keys())
    for o in outbounds:
        if isinstance(o.get("outbounds"), list):
            for target in o["outbounds"]:
                if target not in out_tags:
                    errors.append(f"{rel}: outbound '{o.get('tag')}' references missing '{target}'")
            default_target = o.get("default")
            if default_target and default_target not in o["outbounds"]:
                errors.append(f"{rel}: outbound '{o.get('tag')}' default '{default_target}' missing from its outbounds")
    route_final = data.get("route", {}).get("final")
    if route_final and route_final not in out_tags:
        errors.append(f"{rel}: route.final '{route_final}' missing from outbounds")
    rule_outbounds = collect_rule_outbounds(data.get("route", {}).get("rules", []))
    for target in sorted(rule_outbounds):
        if target not in out_tags:
            errors.append(f"{rel}: route rule references missing outbound '{target}'")
    default_proxy_tag = next((t for t in ("🚀 默认代理", "proxy") if t in out_by_tag), None)
    if default_proxy_tag:
        routed_targets = set(rule_outbounds)
        if route_final:
            routed_targets.add(route_final)
        for target in sorted(routed_targets):
            if target in (default_proxy_tag, "GLOBAL"):
                continue
            obj = out_by_tag.get(target)
            if isinstance(obj, dict) and obj.get("type") == "selector":
                members = obj.get("outbounds", [])
                if isinstance(members, list) and default_proxy_tag not in members:
                    errors.append(
                        f"{rel}: service selector '{target}' must include '{default_proxy_tag}' as a follow-default option"
                    )
    empty_direct_tags = {
        o["tag"]
        for o in outbounds
        if isinstance(o, dict) and o.get("type") == "direct" and set(o.keys()) == {"tag", "type"}
    }
    minor_tuple = tuple(map(int, minor_ver.split(".")))
    for srv in data.get("dns", {}).get("servers", []):
        detour = srv.get("detour") if isinstance(srv, dict) else None
        if detour and detour not in out_tags:
            errors.append(f"{rel}: dns server '{srv.get('tag')}' detour '{detour}' missing from outbounds")
        elif detour and minor_tuple >= (1, 12) and detour in empty_direct_tags:
            errors.append(f"{rel}: dns server '{srv.get('tag')}' detour '{detour}' points to an empty direct outbound")
    for client in data.get("http_clients", []):
        detour = client.get("detour") if isinstance(client, dict) else None
        if detour and detour not in out_tags:
            errors.append(f"{rel}: http_client '{client.get('tag')}' detour '{detour}' missing from outbounds")
        elif detour and detour in empty_direct_tags:
            errors.append(f"{rel}: http_client '{client.get('tag')}' detour '{detour}' points to an empty direct outbound")

    # Device-tier policy checks
    tuns = [i for i in data.get("inbounds", []) if i.get("type") == "tun"]
    if name == "iphone.json":
        if not tuns:
            errors.append(f"{rel}: missing tun inbound")
        else:
            tun = tuns[0]
            if minor_tuple >= (1, 15):
                if "stack" in tun:
                    errors.append(f"{rel}: 1.15+ must omit deprecated tun.stack to use sing-tun stack")
            elif tun.get("stack") != "system":
                errors.append(f"{rel}: expected tun.stack == 'system', got {tun.get('stack')!r}")
            if "strict_route" in tun:
                errors.append(f"{rel}: strict_route is unimplemented on Apple NE and should be omitted")
        if "clash_api" in data.get("experimental", {}):
            errors.append(f"{rel}: clash_api should be omitted on iphone.json")
        if any(o.get("type") == "urltest" for o in outbounds):
            errors.append(f"{rel}: iphone.json must not contain urltest outbounds")

    if name == "router.json":
        if not tuns:
            errors.append(f"{rel}: missing tun inbound")
        else:
            tun = tuns[0]
            if minor_tuple >= (1, 15):
                if "stack" in tun:
                    errors.append(f"{rel}: 1.15+ must omit deprecated tun.stack to use sing-tun stack")
                if tun.get("multi_queue") is not True:
                    errors.append(f"{rel}: 1.15+ router.json requires tun.multi_queue == true")
            elif tun.get("stack") != "system":
                errors.append(f"{rel}: expected tun.stack == 'system', got {tun.get('stack')!r}")
            if tun.get("auto_redirect") is not True:
                errors.append(f"{rel}: router.json requires tun.auto_redirect == true")
            if tun.get("exclude_mptcp") is not True:
                errors.append(f"{rel}: router.json requires tun.exclude_mptcp == true")
            if "platform" in tun:
                errors.append(f"{rel}: router.json must not define tun.platform")
        rules = data.get("route", {}).get("rules", [])
        idx_port53 = next(
            (i for i, r in enumerate(rules) if r.get("port") == 53 and r.get("action") == "hijack-dns"),
            None,
        )
        idx_priv = next(
            (i for i, r in enumerate(rules) if r.get("ip_is_private") is True and r.get("action") == "bypass"),
            None,
        )
        idx_sniff = next((i for i, r in enumerate(rules) if r.get("action") == "sniff"), None)
        bypass_idxs = [i for i, r in enumerate(rules) if r.get("action") == "bypass"]
        if idx_port53 is None or idx_priv is None or idx_port53 >= idx_priv:
            errors.append(f"{rel}: port 53 hijack-dns must appear before ip_is_private bypass")
        if idx_sniff is None or any(i >= idx_sniff for i in bypass_idxs):
            errors.append(f"{rel}: all bypass rules must appear before sniff")

    if name == "sing-box.json" and minor_tuple >= (1, 11):
        if tuns:
            if minor_tuple >= (1, 15):
                if "stack" in tuns[0]:
                    errors.append(f"{rel}: 1.15+ must omit deprecated tun.stack to use sing-tun stack")
            elif tuns[0].get("stack") != "system":
                errors.append(f"{rel}: expected tun.stack == 'system', got {tuns[0].get('stack')!r}")

    if minor_tuple >= (1, 11):
        rules = data.get("route", {}).get("rules", [])
        idx_port53 = next(
            (i for i, r in enumerate(rules) if r.get("port") == 53 and r.get("action") == "hijack-dns"),
            None,
        )
        idx_priv = next(
            (i for i, r in enumerate(rules) if r.get("ip_is_private") is True),
            None,
        )
        idx_sniff = next((i for i, r in enumerate(rules) if r.get("action") == "sniff"), None)
        if idx_port53 is None or idx_priv is None or idx_sniff is None:
            errors.append(f"{rel}: expected port 53 hijack-dns, ip_is_private, and sniff rules")
        else:
            if idx_port53 >= idx_priv:
                errors.append(f"{rel}: port 53 hijack-dns must appear before ip_is_private")
            if idx_priv >= idx_sniff:
                errors.append(f"{rel}: ip_is_private must appear before sniff")

        dns_rules = data.get("dns", {}).get("rules", [])
        idx_first_cm = next((i for i, r in enumerate(dns_rules) if "clash_mode" in r), None)
        idx_lan = next(
            (i for i, r in enumerate(dns_rules) if isinstance(r.get("domain_suffix"), list) and ".lan" in r["domain_suffix"]),
            None,
        )
        if idx_first_cm is not None and idx_lan is not None and idx_lan >= idx_first_cm:
            errors.append(f"{rel}: LAN domain_suffix DNS rule must appear before clash_mode rules")

    if minor_tuple >= (1, 14):
        dns_rules = data.get("dns", {}).get("rules", [])
        idx_first_cm = next((i for i, r in enumerate(dns_rules) if "clash_mode" in r), None)
        idx_pref = next((i for i, r in enumerate(dns_rules) if r.get("preferred_by") == "system"), None)
        if idx_pref is None or (idx_first_cm is not None and idx_pref >= idx_first_cm):
            errors.append(f"{rel}: 1.14+ preferred_by 'system' DNS rule must appear before clash_mode rules")
        has_empty_aaaa = any(
            r.get("type") == "logical"
            and r.get("action") == "predefined"
            and r.get("rcode") == "NOERROR"
            and any(sr.get("query_type") == "AAAA" for sr in r.get("rules", []))
            for r in dns_rules
        )
        if not has_empty_aaaa:
            errors.append(f"{rel}: 1.14+ must include empty AAAA NOERROR guard to prevent FakeIPv6 hijacking")

    if minor_tuple >= (1, 15):
        rules = data.get("route", {}).get("rules", [])
        mixed_resolves = [r for r in rules if r.get("action") == "resolve" and r.get("inbound") == "mixed-in"]
        if not mixed_resolves or any(r.get("route_only") is not True for r in mixed_resolves):
            errors.append(f"{rel}: 1.15+ mixed-in resolve rule must set route_only == true")

    return errors


def render_with_js(json_path: Path, js_path: Path, proxies: list[dict[str, Any]], out_path: Path) -> dict[str, Any]:
    js_code = js_path.read_text(encoding="utf-8")
    raw_json = json_path.read_text(encoding="utf-8")
    wrapper = f"""
const fs = require('fs');
const $arguments = {{ type: 'subscription', name: 'test' }};
const $files = [{json.dumps(raw_json)}];
let $content = '';
async function produceArtifact() {{
  return {json.dumps(proxies, ensure_ascii=False)};
}}
(async () => {{
  {js_code}
  fs.writeFileSync({json.dumps(str(out_path))}, $content, 'utf-8');
}})().catch(e => {{ console.error(e); process.exit(1); }});
"""
    res = subprocess.run(["node", "-e", wrapper], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Node render failed for {json_path} with {js_path}: {res.stderr.strip()}")
    return json.loads(out_path.read_text(encoding="utf-8"))


def fill_without_js(json_path: Path, proxies: list[dict[str, Any]], out_path: Path) -> dict[str, Any]:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    tags = [p["tag"] for p in proxies]
    data["outbounds"].extend(proxies)
    for o in data["outbounds"]:
        if o.get("type") in ("selector", "urltest") and isinstance(o.get("outbounds"), list) and not o["outbounds"]:
            o["outbounds"] = list(tags)
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def assert_rendered_full(rel: str, rendered: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    outbounds = rendered.get("outbounds", [])
    out_by_tag = {o["tag"]: o for o in outbounds if isinstance(o, dict) and "tag" in o}

    # Info nodes must be filtered out completely
    leaked_info = INFO_NODE_TAGS & set(out_by_tag.keys())
    if leaked_info:
        errors.append(f"{rel} (full): airport info nodes not filtered: {sorted(leaked_info)}")

    for tag, obj in out_by_tag.items():
        members = set(obj.get("outbounds", [])) if isinstance(obj.get("outbounds"), list) else set()
        if not members:
            continue
        if "香港" in tag or "HK" in tag or tag in ("hk", "hk-auto"):
            if "HKT 01" not in members:
                errors.append(f"{rel} (full): 'HKT 01' missing from '{tag}'")
        if "台湾" in tag or "TW" in tag or tag in ("tw", "tw-auto"):
            if "US-Network 美国 01" in members:
                errors.append(f"{rel} (full): 'US-Network 美国 01' misclassified into '{tag}'")
            if "新北 01" not in members:
                errors.append(f"{rel} (full): '新北 01' missing from '{tag}'")
        if "日本" in tag or "JP" in tag or tag in ("jp", "jp-auto"):
            if "東京 02" not in members:
                errors.append(f"{rel} (full): '東京 02' missing from '{tag}'")
        if "美国" in tag or "US" in tag:
            for bad in ("Russia RU 01", "Australia AU 01", "HK Plus 02"):
                if bad in members:
                    errors.append(f"{rel} (full): '{bad}' misclassified into '{tag}'")
        if "狮城" in tag or "新加坡" in tag or "SG" in tag or tag in ("sg", "sg-auto"):
            if "新北 01" in members:
                errors.append(f"{rel} (full): '新北 01' misclassified into '{tag}'")
            if "吉隆坡 MY 01" in members:
                errors.append(f"{rel} (full): '吉隆坡 MY 01' misclassified into '{tag}'")
            if "SG Plus 新加坡 01" not in members:
                errors.append(f"{rel} (full): 'SG Plus 新加坡 01' missing from '{tag}'")
    return errors


def assert_rendered_partial(rel: str, rendered: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    outbounds = rendered.get("outbounds", [])
    out_tags = {o["tag"] for o in outbounds if isinstance(o, dict) and "tag" in o}

    for tag in sorted(out_tags):
        if any(marker in tag for marker in ("台湾", "狮城", "新加坡", "美国")):
            errors.append(f"{rel} (partial): empty region group '{tag}' was not pruned")

    if "COMPATIBLE" in out_tags:
        errors.append(f"{rel} (partial): unexpected COMPATIBLE fallback outbound present")

    return errors


def is_prerelease_minor(minor_ver: str) -> bool:
    pinned = PINNED_VERSIONS.get(minor_ver, "")
    return "-" in pinned


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate all sing-box templates and Sub-Store JS scripts.")
    parser.add_argument(
        "--bins-dir",
        default=os.environ.get("SING_BOX_BINS_DIR") or str(Path.home() / ".cache" / "sing-box-bins"),
        help="Directory holding cached sing-box binaries (default: ~/.cache/sing-box-bins).",
    )
    args = parser.parse_args()
    bins_dir = Path(args.bins_dir).expanduser()

    version_dirs = discover_version_dirs()
    if not version_dirs:
        print("ERROR: No <major>.<minor>.x directories found.", file=sys.stderr)
        return 1

    stable_dirs = [(ver, path) for ver, path in version_dirs if not is_prerelease_minor(ver)]
    highest_ver, highest_dir = stable_dirs[-1] if stable_dirs else version_dirs[-1]
    errors: list[str] = []

    # 1. Root sync check (against highest stable release directory)
    root_errors = check_root_sync(highest_dir)
    if root_errors:
        errors.extend(root_errors)
    else:
        print(f"PASS: Root template copies match highest stable {highest_dir.name}/ byte-for-byte as regular files.")

    # Collect all targets: versioned directories + root copies
    targets: list[tuple[str, Path, Path | None]] = []
    for minor_ver, vdir in version_dirs:
        for jp in sorted(vdir.glob("*.json")):
            jsp = jp.with_suffix(".js")
            targets.append((minor_ver, jp, jsp if jsp.is_file() else None))
    for jp in sorted(ROOT.glob("*.json")):
        jsp = jp.with_suffix(".js")
        targets.append((highest_ver, jp, jsp if jsp.is_file() else None))

    # 2. Structural & policy audit
    for minor_ver, jp, _ in targets:
        rel = str(jp.relative_to(ROOT))
        try:
            data = json.loads(jp.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{rel}: invalid JSON: {exc}")
            continue
        errors.extend(audit_template(rel, minor_ver, jp.name, data))

    if errors:
        print("FAIL: Pre-check audit failed:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print(f"PASS: Structural & policy audit passed across {len(targets)} JSON template entries.")

    # 3. Ensure binaries exist for all discovered versions
    bins: dict[str, Path] = {}
    for minor_ver, _ in version_dirs:
        bins[minor_ver] = ensure_sing_box_binary(minor_ver, bins_dir)

    # 4. Render with JS and run `sing-box check`
    check_count = 0
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp)
        for minor_ver, jp, jsp in targets:
            rel = str(jp.relative_to(ROOT))
            safe = rel.replace("/", "__")
            bin_path = bins[minor_ver]

            if jsp is None:
                out_full = out_dir / f"{safe}__full.json"
                fill_without_js(jp, FULL_PROXIES, out_full)
                modes = [("full", out_full)]
            else:
                out_full = out_dir / f"{safe}__full.json"
                out_part = out_dir / f"{safe}__partial.json"
                rendered_full = render_with_js(jp, jsp, FULL_PROXIES, out_full)
                rendered_part = render_with_js(jp, jsp, PARTIAL_PROXIES, out_part)
                errors.extend(assert_rendered_full(rel, rendered_full))
                errors.extend(assert_rendered_partial(rel, rendered_part))
                modes = [("full", out_full), ("partial", out_part)]

            for mode, rendered_path in modes:
                res = subprocess.run(
                    [str(bin_path), "check", "-c", str(rendered_path)],
                    capture_output=True,
                    text=True,
                )
                check_count += 1
                if res.returncode != 0 or res.stderr.strip():
                    detail = (res.stderr.strip() or res.stdout.strip() or f"exit {res.returncode}")
                    errors.append(f"[{minor_ver}] {rel} ({mode}): sing-box check failed: {detail}")
                else:
                    print(f"OK [{minor_ver}] {rel} ({mode})")

    if errors:
        print("\nFAIL: Template validation errors:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"\nPASS: All {check_count} sing-box check runs and JS assertions passed with zero warnings or errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
