"""FastMCP stdio server — BGP tooling for multi-vendor Netmiko devices.

Attach this server from Cursor, Claude Desktop, or another MCP-aware host and pick **ChatGPT,
Claude, Gemini-routed**, or **local** models there; Python remains model-agnostic.
"""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from network_mcp_ce import handlers


mcp = FastMCP("network_mcp_ce")


@mcp.tool()
def list_devices() -> dict[str, Any]:
    """List devices declared in inventory (devices.yaml / NETWORK_DEVICES_PATH)."""
    return handlers.invoke_list_devices()


@mcp.tool()
def bgp_show_summary(device_id: str) -> dict[str, Any]:
    """BGP IPv4 unicast summary (Cisco IOS/IOS-XE show bgp … summary; NX-OS equivalent).

    Vendor selection comes from inventory device_type mapped in docs/vendors.md.
    """
    return handlers.invoke_bgp_show_summary(device_id=device_id.strip())


@mcp.tool()
def bgp_show_neighbors(device_id: str) -> dict[str, Any]:
    """Detailed BGP IPv4 unicast neighbors output for troubleshooting sessions."""
    return handlers.invoke_bgp_show_neighbors(device_id=device_id.strip())


@mcp.tool()
def bgp_show_routes(device_id: str, prefix: str | None = None) -> dict[str, Any]:
    """BGPv4 routing table excerpt; optional IPv4 prefix filter appended to the show."""
    return handlers.invoke_bgp_show_routes(
        device_id=device_id.strip(),
        prefix=(prefix.strip() if prefix else None),
    )


@mcp.tool()
def run_ping(target: str, count: int | None = None) -> dict[str, Any]:
    """ICMP echo (POSIX ping). Targets must resolve to inventory IPs or diag allowlists."""
    return handlers.invoke_ping(target.strip(), count=count)


@mcp.tool()
def run_traceroute(target: str, max_hops: int | None = None) -> dict[str, Any]:
    """Traceroute / tracepath to allowed targets."""
    return handlers.invoke_traceroute(target.strip(), max_hops=max_hops)


@mcp.tool()
def http_check(url: str) -> dict[str, Any]:
    """HTTP(S) GET with redirects disabled — host portion must match allowlisting rules."""
    return handlers.invoke_http_check(url.strip())


@mcp.tool()
def bgp_stage_neighbor_change(
    device_id: str,
    local_as: int,
    neighbor_ip: str,
    remote_as: int,
    description: str | None = None,
) -> dict[str, Any]:
    """Stage a BGP neighbor configuration block WITHOUT applying yet.

    Returns draft_id plus confirm_token. Human must authorize apply_draft.
    """
    return handlers.invoke_bgp_stage_neighbor(
        device_id=device_id.strip(),
        local_as=local_as,
        neighbor_ip=neighbor_ip.strip(),
        remote_as=remote_as,
        description=(description.strip() if description else None),
    )


@mcp.tool()
def bgp_apply_draft(draft_id: str, confirm_token: str) -> dict[str, Any]:
    """Apply staged configuration after validating confirm_token."""
    return handlers.invoke_bgp_apply_draft(
        draft_id=draft_id.strip(),
        confirm_token=confirm_token.strip(),
    )


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
