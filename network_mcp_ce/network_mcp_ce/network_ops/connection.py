"""Netmiko connection wrapper."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException

from network_mcp_ce.network_ops.audit import audit
from network_mcp_ce.network_ops.inventory import Device
from network_mcp_ce.settings import connection_defaults


@contextmanager
def device_session(device: Device) -> Iterator[Any]:
    defaults = connection_defaults()
    if not defaults.get("username"):
        raise ValueError(
            "NETWORK_USER is required in the environment for SSH sessions.",
        )

    params: dict[str, Any] = {
        "device_type": device.device_type,
        "host": device.mgmt_ip,
        "username": defaults["username"],
        "password": defaults.get("password"),
        "port": defaults.get("port"),
        "timeout": defaults.get("timeout"),
    }
    audit("ssh_connect_attempt", device_id=device.id)
    try:
        conn = ConnectHandler(**params)
    except NetmikoTimeoutException as e:
        audit("ssh_connect_failed", device_id=device.id, error=str(e))
        raise ValueError(f"SSH timeout to {device.id}: {e}") from e
    except Exception as e:
        audit("ssh_connect_failed", device_id=device.id, error=str(e))
        raise
    try:
        yield conn
    finally:
        try:
            conn.disconnect()
        except Exception:
            pass
        audit("ssh_disconnect", device_id=device.id)


def send_show(device: Device, command: str, expect_string: str | None = None) -> str:
    with device_session(device) as conn:
        audit("device_show", device_id=device.id, command=command)
        if expect_string:
            return conn.send_command(command, expect_string=expect_string)
        return conn.send_command(command)


def send_config(device: Device, config_lines: list[str]) -> str:
    with device_session(device) as conn:
        audit("device_config_push", device_id=device.id, lines=len(config_lines))
        out = conn.send_config_set(config_lines)
        audit("device_config_saved", device_id=device.id)
        return out or ""
