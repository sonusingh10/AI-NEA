"""Staged BGP config drafts + confirmation-token apply."""

from __future__ import annotations

import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

import ipaddress
from pydantic import BaseModel, Field, field_validator

from network_mcp_ce.network_ops.audit import audit
from network_mcp_ce.network_ops.connection import send_config, send_show
from network_mcp_ce.network_ops.inventory import get_device
from network_mcp_ce.network_ops.vendor.registry import vendor_for_device_type
from network_mcp_ce.settings import load_app_config


class NeighborDraftInput(BaseModel):
    device_id: str
    local_as: int = Field(..., ge=1, le=4294967295)
    neighbor_ip: str
    remote_as: int = Field(..., ge=1, le=4294967295)
    description: str | None = Field(None, max_length=240)

    model_config = {"extra": "forbid"}

    @field_validator("device_id")
    @classmethod
    def strip_device(cls, v: str) -> str:
        x = v.strip()
        if not x:
            raise ValueError("device_id required")
        return x

    @field_validator("neighbor_ip")
    @classmethod
    def neighbor_ip_must_be_ip(cls, v: str) -> str:
        addr = ipaddress.ip_address(v.strip())
        return str(addr)

    @field_validator("description")
    @classmethod
    def description_strip(cls, v: str | None) -> str | None:
        if v is None:
            return None
        s = v.strip()
        if not s:
            return None
        return s[:240]


@dataclass
class DraftRecord:
    device_id: str
    rendered_lines: list[str]
    confirm_token_hash: str
    created_ts: datetime
    preview_text: str
    vendor_name: str
    extras: dict[str, Any] = field(default_factory=dict)


def _token_hash(tok: str) -> str:
    import hashlib

    return hashlib.sha256(tok.encode("utf-8")).hexdigest()


_drafts: dict[str, DraftRecord] = {}

NEIGHBOR_DRAFT_TYPE = "bgp_neighbor_v1"


def _purge_expired() -> None:
    cfg = load_app_config()
    now = datetime.now(UTC)
    ttl = timedelta(seconds=cfg.draft_ttl_seconds)
    for draft_id in list(_drafts):
        ts = _drafts[draft_id].created_ts
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=UTC)
        if now - ts > ttl:
            _drafts.pop(draft_id, None)


def stage_neighbor_change(params: dict[str, Any]) -> dict[str, Any]:
    _purge_expired()
    inp = NeighborDraftInput.model_validate(params)
    dev = get_device(inp.device_id)
    klass = vendor_for_device_type(dev.device_type)
    lines = klass.render_neighbor_config(
        local_as=inp.local_as,
        neighbor_ip=inp.neighbor_ip,
        remote_as=inp.remote_as,
        description=inp.description,
    )
    token = secrets.token_urlsafe(18)
    draft_id = secrets.token_hex(12)
    _drafts[draft_id] = DraftRecord(
        device_id=dev.id,
        rendered_lines=lines,
        confirm_token_hash=_token_hash(token),
        created_ts=datetime.now(UTC),
        preview_text="\n".join(lines),
        vendor_name=klass.__name__,
    )
    audit(
        "draft_created",
        draft_id=draft_id,
        type=NEIGHBOR_DRAFT_TYPE,
        device_id=dev.id,
    )
    return {
        "ok": True,
        "draft_id": draft_id,
        "confirm_token": token,
        "device_id": dev.id,
        "vendor": klass.__name__,
        "rendered_commands": lines,
        "note": (
            "Call bgp_apply_draft with draft_id AND confirm_token only after verifying "
            "the preview on the device/OS you expect.",
        ),
    }


def apply_draft(draft_id: str, confirm_token: str) -> dict[str, Any]:
    _purge_expired()
    rec = _drafts.get(draft_id.strip())
    if not rec:
        return {"ok": False, "error": "Unknown or expired draft_id"}
    incoming = _token_hash(confirm_token.strip())
    if not secrets.compare_digest(rec.confirm_token_hash, incoming):
        audit("draft_apply_denied_bad_token", draft_id=draft_id)
        return {"ok": False, "error": "Invalid confirmation token"}

    dev = get_device(rec.device_id)
    try:
        output = send_config(dev, rec.rendered_lines)
    except Exception as e:
        audit("draft_apply_failed", draft_id=draft_id, device_id=dev.id, error=str(e))
        return {"ok": False, "error": str(e)}

    klass = vendor_for_device_type(dev.device_type)
    verify_cmd = klass.show_command("summary_ipv4_unicast")
    verify_out = send_show(dev, verify_cmd)

    audit("draft_apply_ok", draft_id=draft_id, device_id=dev.id)
    _drafts.pop(draft_id, None)
    return {
        "ok": True,
        "device_id": dev.id,
        "config_ack": output,
        "verification_command": verify_cmd,
        "verification_output": verify_out[:8000],
    }
