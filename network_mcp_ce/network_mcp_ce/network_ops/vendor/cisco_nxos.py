"""Cisco NX-OS BGP adapter (nxos_ssh)."""

from __future__ import annotations

from network_mcp_ce.network_ops.vendor.base import VendorAdapter


class CiscoNXOSVendor(VendorAdapter):
    @classmethod
    def show_command(cls, alias: str) -> str:
        cls.assert_alias_allowed(alias)
        mapping = {
            "summary_ipv4_unicast": "show bgp ipv4 unicast summary",
            "neighbors_ipv4_unicast": "show bgp ipv4 unicast neighbors",
            "routes_ipv4_unicast": "show bgp ipv4 unicast",
        }
        return mapping[alias]

    @classmethod
    def render_neighbor_config(
        cls,
        *,
        local_as: int,
        neighbor_ip: str,
        remote_as: int,
        description: str | None,
    ) -> list[str]:
        lines = [
            f"router bgp {local_as}",
            f"  neighbor {neighbor_ip} remote-as {remote_as}",
        ]
        if description:
            safe = description.replace("\n", " ").strip()[:240]
            lines.append(f"  neighbor {neighbor_ip} description {safe}")
        lines.extend(
            [
                "  address-family ipv4 unicast",
                "    neighbor {n} activate".format(n=neighbor_ip),
                "  exit",
            ],
        )
        return lines
