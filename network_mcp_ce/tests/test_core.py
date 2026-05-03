"""Tests requiring no live network."""

from __future__ import annotations

from pathlib import Path

import pytest

from network_mcp_ce.network_ops.commit import stage_neighbor_change
from network_mcp_ce.network_ops.diagnostics import diagnostic_target_allowed
from network_mcp_ce.network_ops.inventory import invalidate_inventory_cache, load_inventory
from network_mcp_ce.network_ops.vendor.cisco_ios import CiscoIOSVendor
from network_mcp_ce.settings import invalidate_runtime_caches


@pytest.fixture
def wired_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    devices = tmp_path / "devices.yaml"
    devices.write_text(
        """
devices:
  - id: r1
    hostname: r1.example.net
    mgmt_ip: 192.0.2.10
    device_type: cisco_ios
""",
        encoding="utf-8",
    )
    cfg = tmp_path / "network_mcp_ce_config.yaml"
    cfg.write_text(
        f"""audit_log_path: "{tmp_path / "audit.jsonl"}"
diag_allowed_cidrs: []
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("NETWORK_DEVICES_PATH", str(devices))
    monkeypatch.setenv("NETWORK_MCP_CONFIG_PATH", str(cfg))
    monkeypatch.delenv("NETWORK_USER", raising=False)
    invalidate_runtime_caches()
    invalidate_inventory_cache()
    return tmp_path


def test_inventory_load(wired_env: Path) -> None:
    inv = load_inventory()
    assert len(inv.devices) == 1
    assert inv.devices[0].id == "r1"


def test_ios_neighbor_render_lines() -> None:
    lines = CiscoIOSVendor.render_neighbor_config(
        local_as=65001,
        neighbor_ip="10.11.12.13",
        remote_as=65002,
        description="peer-a",
    )
    joined = "\n".join(lines)
    assert "router bgp 65001" in joined
    assert "10.11.12.13" in joined
    assert "65002" in joined
    assert "peer-a" in joined


def test_diag_allows_inventory_ip(wired_env: Path) -> None:
    ok, rule = diagnostic_target_allowed("192.0.2.10")
    assert ok is True
    assert rule == "inventory_mgmt_ip"


def test_stage_neighbor_draft(wired_env: Path) -> None:
    res = stage_neighbor_change(
        {
            "device_id": "r1",
            "local_as": 65001,
            "neighbor_ip": "198.51.100.5",
            "remote_as": 65010,
            "description": "ix-peer",
        },
    )
    assert res.get("ok") is True
    assert "draft_id" in res
    assert "confirm_token" in res
