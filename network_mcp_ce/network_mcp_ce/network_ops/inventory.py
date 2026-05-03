"""Device inventory YAML loader."""

from __future__ import annotations

import ipaddress
import re
from functools import lru_cache
from typing import Annotated

import yaml
from pydantic import BaseModel, Field, field_validator

from network_mcp_ce.settings import devices_path


_ID_RE = re.compile(r"^[a-z][a-z0-9_-]{0,62}$")


class Device(BaseModel):
    id: Annotated[
        str, Field(description="Stable identifier used in MCP tool calls")
    ]
    hostname: str
    mgmt_ip: str
    device_type: str

    model_config = {"extra": "forbid"}

    @field_validator("id")
    @classmethod
    def validate_id_slug(cls, v: str) -> str:
        v = v.strip()
        if not _ID_RE.match(v):
            raise ValueError(f"device.id must match {_ID_RE.pattern}: {v!r}")
        return v

    @field_validator("mgmt_ip")
    @classmethod
    def validate_mgmt_ip(cls, v: str) -> str:
        addr = ipaddress.ip_address(v.strip())
        return str(addr)

    @field_validator("hostname")
    @classmethod
    def strip_hostname(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("hostname must be non-empty")
        return v

    @field_validator("device_type")
    @classmethod
    def normalize_device_type(cls, v: str) -> str:
        return v.strip()


class Inventory(BaseModel):
    devices: list[Device]


@lru_cache
def load_inventory() -> Inventory:
    path = devices_path()
    if not path.is_file():
        raise FileNotFoundError(
            f"Inventory not found at {path}. Copy devices.example.yaml to devices.yaml.",
        )
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    inv = Inventory.model_validate(raw)

    dup = [d.id for d in inv.devices]
    dup_set = {x for x in dup if dup.count(x) > 1}
    if dup_set:
        raise ValueError(f"Duplicate device ids: {sorted(dup_set)!r}")

    return inv


def invalidate_inventory_cache() -> None:
    load_inventory.cache_clear()


def get_device(device_id: str) -> Device:
    inv = load_inventory()
    device_id_norm = device_id.strip().lower()
    for dev in inv.devices:
        if dev.id.strip().lower() == device_id_norm:
            return dev
    ids = sorted(d.id for d in inv.devices)
    raise KeyError(f"Unknown device_id {device_id!r}. Known: {ids}")
