"""Vendor-specific BGP show strings and config rendering."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar


class BGPShowAlias:
    SUMMARY_IPV4_UNICAST = "summary_ipv4_unicast"
    NEIGHBORS_IPV4_UNICAST = "neighbors_ipv4_unicast"
    ROUTES_IPV4_UNICAST = "routes_ipv4_unicast"


class VendorAdapter(ABC):
    allow_show_aliases: ClassVar[frozenset[str]] = frozenset(
        {
            BGPShowAlias.SUMMARY_IPV4_UNICAST,
            BGPShowAlias.NEIGHBORS_IPV4_UNICAST,
            BGPShowAlias.ROUTES_IPV4_UNICAST,
        },
    )

    @classmethod
    @abstractmethod
    def show_command(cls, alias: str) -> str: ...

    @classmethod
    def assert_alias_allowed(cls, alias: str) -> None:
        if alias not in cls.allow_show_aliases:
            supported = sorted(cls.allow_show_aliases)
            raise ValueError(f"Unsupported show alias {alias!r}; try one of {supported}")

    @classmethod
    @abstractmethod
    def render_neighbor_config(
        cls,
        *,
        local_as: int,
        neighbor_ip: str,
        remote_as: int,
        description: str | None,
    ) -> list[str]: ...
