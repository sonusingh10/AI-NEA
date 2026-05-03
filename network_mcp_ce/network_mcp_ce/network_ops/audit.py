"""Append-only structured audit logging (JSON lines)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from network_mcp_ce.settings import load_app_config


def audit(action: str, **fields: Any) -> None:
    cfg = load_app_config()
    record = {"ts": datetime.now(UTC).isoformat(timespec="seconds"), "action": action}
    record.update(fields)
    line = json.dumps(record, default=str)
    cfg.audit_log_path.parent.mkdir(parents=True, exist_ok=True)
    with cfg.audit_log_path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
