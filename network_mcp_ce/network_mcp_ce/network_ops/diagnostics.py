"""Read-only probes (ping/trace/http) gated by inventory + config allowlists."""

from __future__ import annotations

import ipaddress
import platform
import re
import shutil
import subprocess
from urllib.parse import urlparse

import httpx

from network_mcp_ce.network_ops.audit import audit
from network_mcp_ce.network_ops.inventory import load_inventory
from network_mcp_ce.settings import load_app_config


def _parse_cidr(c: str) -> ipaddress._BaseNetwork:
    return ipaddress.ip_network(c.strip(), strict=False)


def diagnostic_target_allowed(hostname_or_ip: str) -> tuple[bool, str]:
    cfg = load_app_config()
    target = hostname_or_ip.strip()
    target_lower = target.lower()

    cfg_ip_norm: set[str] = set()
    for x in cfg.diag_allowed_ips:
        xx = x.strip()
        try:
            cfg_ip_norm.add(str(ipaddress.ip_address(xx)))
        except ValueError:
            cfg_ip_norm.add(xx.lower())

    try:
        inv = load_inventory()
    except FileNotFoundError:
        inv = None
    except Exception:
        inv = None

    ip_obj: ipaddress._BaseAddress | None = None
    try:
        ip_obj = ipaddress.ip_address(target)
    except ValueError:
        ip_obj = None

    normalized_target_ip = str(ip_obj) if ip_obj is not None else None

    if normalized_target_ip is not None and normalized_target_ip in cfg_ip_norm:
        return True, "diag_allowed_ips"

    extra_lower = {x.strip().lower() for x in cfg.diag_allowed_ips}
    if target_lower in extra_lower:
        return True, "diag_allowed_ips"

    if inv:
        for d in inv.devices:
            hn = str(d.hostname).strip().lower()
            if hn == target_lower:
                return True, "inventory_hostname"
            mip = str(d.mgmt_ip).strip()
            try:
                if normalized_target_ip and mip == normalized_target_ip:
                    return True, "inventory_mgmt_ip"
                if target == mip:
                    return True, "inventory_mgmt_ip"
            except Exception:
                pass

    if ip_obj is not None:
        for cidr in cfg.diag_allowed_cidrs:
            try:
                net = _parse_cidr(cidr)
                if ip_obj in net:
                    return True, "diag_allowed_cidr"
            except ValueError:
                continue




def assert_diag_target(target: str) -> None:
    ok, rule = diagnostic_target_allowed(target)
    audit("diag_target_check", target=target, allowed=ok, rule=rule)
    if not ok:
        raise ValueError(
            f"Target {target!r} is not permitted. Add inventory entry, diag_allowed_ips, "
            "or diag_allowed_cidrs.",
        )


def parse_http_scheme_host(url: str) -> tuple[str, str]:
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() not in ("https", "http"):
        raise ValueError("Only http(s) URLs are supported for diagnostics.")
    if not parsed.hostname:
        raise ValueError("URL must include a host.")
    return parsed.scheme.lower(), parsed.hostname.strip()


def run_ping(target: str, count: int | None = None) -> dict[str, object]:
    cfg = load_app_config()
    assert_diag_target(target)
    n = int(count if count is not None else min(5, cfg.diag_max_ping_count))
    n = max(1, min(n, cfg.diag_max_ping_count))
    timeout = cfg.diag_ping_timeout_seconds

    ping_bin = shutil.which("ping")
    if not ping_bin:
        audit("diag_ping_missing_ping_binary")
        raise RuntimeError("ping binary not found on PATH.")

    sys = platform.system().lower()
    if sys == "windows":
        cmd = [ping_bin, "-n", str(n), target]
    else:
        cmd = [ping_bin, "-c", str(n), target]

    audit("diag_ping_start", target=target, count=n)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=float(timeout))
    except subprocess.TimeoutExpired as e:
        audit("diag_ping_timeout", target=target)
        return {"ok": False, "error": str(e)}
    stdout = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    audit("diag_ping_done", target=target, returncode=proc.returncode)
    return {"ok": proc.returncode == 0, "returncode": proc.returncode, "output": stdout[:8000]}


def run_traceroute(target: str, max_hops: int | None = None) -> dict[str, object]:
    cfg = load_app_config()
    assert_diag_target(target)
    hops = int(max_hops if max_hops is not None else cfg.diag_traceroute_max_hops)
    hops = max(1, min(hops, 64))
    timeout = cfg.diag_traceroute_timeout_seconds

    tr_bin = shutil.which("traceroute")
    trace_bin = shutil.which("tracepath")
    if tr_bin:
        cmd = [tr_bin, "-m", str(hops)]
        sys = platform.system().lower()
        if sys != "windows" and sys != "darwin":
            cmd.extend(["-w", str(min(30, cfg.diag_ping_timeout_seconds))])
        cmd.append(target)
        binary = tr_bin
    elif trace_bin:
        cmd = [trace_bin, target]
        binary = trace_bin
    else:
        raise RuntimeError("Neither traceroute nor tracepath exists on PATH.")

    audit("diag_traceroute_start", binary=binary, target=target, hops=hops)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=float(timeout))
    except subprocess.TimeoutExpired as e:
        return {"ok": False, "error": str(e)}
    out = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    audit(
        "diag_traceroute_done",
        binary=binary,
        target=target,
        returncode=proc.returncode,
    )
    return {"ok": proc.returncode == 0, "returncode": proc.returncode, "output": out[:12000]}


def http_probe(url: str) -> dict[str, object]:
    cfg = load_app_config()
    scheme, host = parse_http_scheme_host(url)
    assert_diag_target(host)

    audit("diag_http_start", scheme=scheme, host=host)
    timeout_s = cfg.diag_http_timeout_seconds
    limits = cfg.diag_http_max_body_bytes
    with httpx.Client(
        timeout=float(timeout_s),
        follow_redirects=False,
        trust_env=False,
    ) as client:
        resp = client.get(url, headers={"User-Agent": "network-mcp-ce/0.1"})
        cnt = resp.content[:limits]
        body_preview = cnt.decode("utf-8", errors="replace")

    audit(
        "diag_http_done",
        host=host,
        status_code=str(resp.status_code),
    )
    headers_truncated = dict(list(resp.headers.items())[:32])
    return {
        "ok": 200 <= resp.status_code < 400,
        "status_code": resp.status_code,
        "headers_truncated": headers_truncated,
        "body_preview": body_preview,
        "scheme": scheme,
    }
