#!/usr/bin/env python3
"""Apply overrides.config onto an OpenWrt/ImmortalWrt .config and verify core symbols."""
import re
import sys
from pathlib import Path

CONFIG = Path(".config")
OVERRIDES = Path("r619ac/overrides.config")

SYM_RE = re.compile(r"^(?:#\s+)?(CONFIG_[A-Za-z0-9_-]+)(?:=.*|\s+is\s+not\s+set)?\s*$")

CORE_REQUIRED = [
    "CONFIG_TARGET_ipq40xx",
    "CONFIG_TARGET_ipq40xx_generic",
    "CONFIG_TARGET_ipq40xx_generic_DEVICE_p2w_r619ac-128m",
    "CONFIG_PACKAGE_luci",
    "CONFIG_PACKAGE_luci-theme-argon",
    "CONFIG_PACKAGE_luci-proto-ipv6",
    "CONFIG_PACKAGE_odhcp6c",
    "CONFIG_PACKAGE_odhcpd-ipv6only",
    "CONFIG_PACKAGE_luci-app-upnp",
    "CONFIG_PACKAGE_luci-app-wechatpush",
    "CONFIG_PACKAGE_luci-app-turboacc",
    "CONFIG_PACKAGE_kmod-nft-offload",
    "CONFIG_PACKAGE_luci-app-diskman",
    "CONFIG_PACKAGE_kmod-ath10k-ct",
    "CONFIG_PACKAGE_ath10k-firmware-qca4019-ct",
    "CONFIG_PACKAGE_kmod-hwmon-core",
    "CONFIG_PACKAGE_kmod-zram",
    "CONFIG_PACKAGE_zram-swap",
    "CONFIG_PACKAGE_fakehttp",
    "CONFIG_PACKAGE_luci-app-fakehttp",
    "CONFIG_PACKAGE_nftables-json",
    "CONFIG_PACKAGE_kmod-nfnetlink-queue",
    "CONFIG_PACKAGE_kmod-nft-queue",
]

CORE_DISABLED = [
    "CONFIG_PACKAGE_luci-app-ddns",
    "CONFIG_PACKAGE_ddns-scripts",
    "CONFIG_PACKAGE_kmod-ath10k",
    "CONFIG_PACKAGE_ipq-wifi-p2w_r619ac",
    "CONFIG_PACKAGE_wpad-openssl",
    "CONFIG_PACKAGE_luci-app-samba4",
    "CONFIG_PACKAGE_samba4-server",
    "CONFIG_PACKAGE_vsftpd",
    "CONFIG_PACKAGE_luci-app-vsftpd",
]


def parse_overrides():
    kv = {}
    for raw in OVERRIDES.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise ValueError(f"Bad override line: {raw}")
        key, val = line.split("=", 1)
        key, val = key.strip(), val.strip()
        if not key.startswith("CONFIG_") or val not in ("y", "n"):
            raise ValueError(f"Bad override line: {raw}")
        kv[key] = val
    return kv


def format_line(key, val):
    return f"{key}=y" if val == "y" else f"# {key} is not set"


def load_config():
    values = {}
    for raw in CONFIG.read_text(encoding="utf-8").splitlines():
        m = SYM_RE.match(raw.strip())
        if not m:
            continue
        key = m.group(1)
        if raw.strip().startswith("#"):
            values[key] = "n"
        elif "=y" in raw:
            values[key] = "y"
        elif "=n" in raw:
            values[key] = "n"
        else:
            values[key] = "str"
    return values


def apply():
    kv = parse_overrides()
    lines = CONFIG.read_text(encoding="utf-8").splitlines()
    out = []
    seen = set()
    for raw in lines:
        m = SYM_RE.match(raw.strip())
        if m and m.group(1) in kv:
            key = m.group(1)
            if key not in seen:
                out.append(format_line(key, kv[key]))
                seen.add(key)
            continue
        out.append(raw)
    for key, val in kv.items():
        if key not in seen:
            out.append(format_line(key, val))
    CONFIG.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Applied {len(kv)} overrides to {CONFIG}")


def verify():
    values = load_config()
    missing_y = [k for k in CORE_REQUIRED if values.get(k) != "y"]
    still_y = [k for k in CORE_DISABLED if values.get(k) == "y"]
    if missing_y:
        print("ERROR: required symbols not enabled:", ", ".join(missing_y), file=sys.stderr)
    if still_y:
        print("ERROR: forbidden symbols still enabled:", ", ".join(still_y), file=sys.stderr)
    if missing_y or still_y:
        sys.exit(1)
    print("Config verification PASSED")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "apply"
    if mode == "apply":
        apply()
    elif mode == "verify":
        verify()
    else:
        raise SystemExit("usage: apply_config.py [apply|verify]")
