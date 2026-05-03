# BGP vendor adapters

For **which LLM (ChatGPT, Claude, …) drives MCP tools**, see [llm-and-clients.md](llm-and-clients.md).

# Adding vendors

Implement a subclass of `network_mcp_ce.network_ops.vendor.base.VendorAdapter` with:

- `show_command(alias)` returning the exact privileged-exec CLI string per alias (`summary_ipv4_unicast`, `neighbors_ipv4_unicast`, `routes_ipv4_unicast`).
- `render_neighbor_config(...) -> list[str]` returning individual configuration lines suited for `send_config_set` on that platform.

Map the Netmiko `device_type` string inside `vendor/registry.py`:

```python
from network_mcp_ce.network_ops.vendor.registry import register_alias

register_alias("arista_eos", AristaEOSVendor)
```

Prefer **narrow, audited** command strings rather than free-form prompts from LLMs.

## Stock mappings (v1)

| `device_type` (examples) | Adapter |
|---------------------------|---------|
| `cisco_ios`, `cisco_xe`, `cisco_ios_telnet` | `CiscoIOSVendor` — `show bgp ipv4 unicast …` |
| `classic_ios` (manual fallback) | `CiscoClassicIOSVendor` — `show ip bgp …` |
| `cisco_nxos` | `CiscoNXOSVendor` |

If your ISR still lacks `address-family` syntax for neighbors, customize `render_neighbor_config` in your own adapter subclass.
