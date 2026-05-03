"""Load runtime configuration from YAML + environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class AppConfig(BaseModel):
    dry_run_requires_confirm: bool = True
    audit_log_path: Path = Path(".network_mcp_ce_audit.jsonl")
    diag_allowed_ips: list[str] = Field(default_factory=list)
    diag_allowed_cidrs: list[str] = Field(default_factory=list)
    diag_max_ping_count: int = 5
    diag_ping_timeout_seconds: int = 8
    diag_traceroute_max_hops: int = 20
    diag_traceroute_timeout_seconds: int = 60
    diag_http_timeout_seconds: int = 15
    diag_http_max_body_bytes: int = 262144
    draft_ttl_seconds: int = 3600


DEFAULT_CONFIG_NAME = "network_mcp_ce_config.yaml"


def _load_yaml_optional(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    assert isinstance(raw, dict)
    return raw


@lru_cache
def devices_path() -> Path:
    p = os.environ.get("NETWORK_DEVICES_PATH", "").strip()
    if p:
        return Path(p).expanduser()
    return Path("devices.yaml")


@lru_cache
def load_app_config() -> AppConfig:
    cfg_path_env = os.environ.get("NETWORK_MCP_CONFIG_PATH", "").strip()
    if cfg_path_env:
        p = Path(cfg_path_env).expanduser()
        data = _load_yaml_optional(p)
    else:
        cwd = Path.cwd()
        fallback = cwd / DEFAULT_CONFIG_NAME
        data = _load_yaml_optional(fallback)
        if not data:
            repo_root = Path(__file__).resolve().parent.parent
            data = _load_yaml_optional(repo_root / DEFAULT_CONFIG_NAME)
    return AppConfig.model_validate(data)


def connection_defaults() -> dict[str, Any]:
    return {
        "username": os.environ.get("NETWORK_USER", "").strip(),
        "password": os.environ.get("NETWORK_PASSWORD", ""),
        "port": int(os.environ.get("NETWORK_SSH_PORT", "22") or "22"),
        "timeout": int(os.environ.get("NETWORK_SSH_TIMEOUT", "30") or "30"),
    }


def require_confirm_token_setting() -> bool:
    raw = os.environ.get("BGP_REQUIRE_CONFIRM_TOKEN", "true").lower()
    return raw in ("1", "true", "yes", "on")


def invalidate_runtime_caches() -> None:
    """Clear LRU caches after changing NETWORK_* env paths (tests/interactive hacks)."""

    devices_path.cache_clear()
    load_app_config.cache_clear()
