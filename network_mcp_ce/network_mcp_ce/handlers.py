"""Public operations used by MCP tools and optional voice/console orchestrator.

`mcp_server` and `interfaces/voice` both dispatch here — swap LLM backends in **the MCP
host** or in `interfaces/voice/llm_config.py`, not inside these functions.
"""

from __future__ import annotations

from network_mcp_ce.network_ops.commit import apply_draft, stage_neighbor_change
from network_mcp_ce.network_ops.connection import send_show
from network_mcp_ce.network_ops.diagnostics import (
    http_probe as diag_http_probe,
    run_ping as diag_run_ping,
    run_traceroute as diag_run_traceroute,
)
from network_mcp_ce.network_ops.inventory import get_device, load_inventory
from network_mcp_ce.network_ops.vendor.registry import vendor_for_device_type


def fmt_error(kind: str, detail: str) -> dict[str, object]:
    return {"ok": False, "kind": kind, "error": detail}


def invoke_list_devices() -> dict[str, object]:
    try:
        inv = load_inventory()
    except FileNotFoundError as e:
        return fmt_error("inventory_missing", str(e))
    except ValueError as e:
        return fmt_error("inventory_invalid", str(e))
    return {
        "ok": True,
        "devices": [
            {
                "id": d.id,
                "hostname": d.hostname,
                "mgmt_ip": d.mgmt_ip,
                "device_type": d.device_type,
            }
            for d in inv.devices
        ],
        "supports": (
            "Cisco IOS / IOS-XE / NX-OS style Netmiko device_type values mapped in docs/vendors.md"
        ),
    }


def invoke_bgp_show_summary(device_id: str) -> dict[str, object]:
    try:
        dev = get_device(device_id)
        klass = vendor_for_device_type(dev.device_type)
        cmd = klass.show_command("summary_ipv4_unicast")
        out = send_show(dev, cmd)
        return {"ok": True, "device_id": dev.id, "command": cmd, "output": out[:12000]}
    except Exception as e:
        return fmt_error(type(e).__name__, str(e))


def invoke_bgp_show_neighbors(device_id: str) -> dict[str, object]:
    try:
        dev = get_device(device_id)
        klass = vendor_for_device_type(dev.device_type)
        cmd = klass.show_command("neighbors_ipv4_unicast")
        out = send_show(dev, cmd)
        return {"ok": True, "device_id": dev.id, "command": cmd, "output": out[:12000]}
    except Exception as e:
        return fmt_error(type(e).__name__, str(e))


def invoke_bgp_show_routes(device_id: str, prefix: str | None = None) -> dict[str, object]:
    try:
        dev = get_device(device_id)
        klass = vendor_for_device_type(dev.device_type)
        cmd = klass.show_command("routes_ipv4_unicast")
        if prefix and prefix.strip():
            safe_prefix = prefix.strip().replace("|", "").replace("`", "").replace("\\", "")[:160]
            show_cmd = f"{cmd} {safe_prefix}".strip()
        else:
            show_cmd = cmd
        out = send_show(dev, show_cmd)
        return {"ok": True, "device_id": dev.id, "command": show_cmd, "output": out[:12000]}
    except Exception as e:
        return fmt_error(type(e).__name__, str(e))


def invoke_ping(target: str, count: int | None = None) -> dict[str, object]:
    try:
        return diag_run_ping(target, count=count)
    except Exception as e:
        return fmt_error(type(e).__name__, str(e))


def invoke_traceroute(target: str, max_hops: int | None = None) -> dict[str, object]:
    try:
        return diag_run_traceroute(target, max_hops=max_hops)
    except Exception as e:
        return fmt_error(type(e).__name__, str(e))


def invoke_http_check(url: str) -> dict[str, object]:
    try:
        return diag_http_probe(url)
    except Exception as e:
        return fmt_error(type(e).__name__, str(e))


def invoke_bgp_stage_neighbor(**kwargs: object) -> dict[str, object]:
    try:
        return stage_neighbor_change(dict(kwargs))
    except Exception as e:
        return fmt_error(type(e).__name__, str(e))


def invoke_bgp_apply_draft(draft_id: str, confirm_token: str) -> dict[str, object]:
    return apply_draft(draft_id=draft_id, confirm_token=confirm_token)
