"""Resolve Netmiko device_type string to VendorAdapter."""

from __future__ import annotations

from network_mcp_ce.network_ops.vendor.base import VendorAdapter
from network_mcp_ce.network_ops.vendor.cisco_ios import (
    CiscoClassicIOSVendor,
    CiscoIOSVendor,
)
from network_mcp_ce.network_ops.vendor.cisco_nxos import CiscoNXOSVendor


_DT_MAP: dict[str, type[VendorAdapter]] = {
    "cisco_ios": CiscoIOSVendor,
    "cisco_ios_telnet": CiscoIOSVendor,
    "cisco_xe": CiscoIOSVendor,
    "cisco_xr": CiscoIOSVendor,
    "cisco_asa": CiscoIOSVendor,
    "cisco_nxos": CiscoNXOSVendor,
    "classic_ios": CiscoClassicIOSVendor,
}


def vendor_for_device_type(device_type: str) -> type[VendorAdapter]:
    key = device_type.strip().lower()
    if key in _DT_MAP:
        return _DT_MAP[key]

    normalized = (
        key.replace("-", "")
        .replace("_", "")
    )
    if normalized in ("cisconxos", "nxosssh"):
        return CiscoNXOSVendor
    raise ValueError(
        f"No vendor adapter mapped for Netmiko device_type {device_type!r}. "
        f"Mapped types: {sorted(_DT_MAP)}",
    )


def register_alias(device_type: str, klass: type[VendorAdapter]) -> None:
    _DT_MAP[device_type.strip().lower()] = klass
