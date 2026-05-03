# Example configurations

Copy and edit paths before use.

## Cursor / VS Code MCP (stdio)

Merge into your MCP servers config (locations vary by app version):

- Cursor: MCP settings UI or project `.cursor/mcp.json`.
- Claude Desktop: `claude_desktop_config.json`.

See `mcp-servers.sample.json`.

## Model choice reminder

Which **ChatGPT / Claude / other** brain runs against these tools is **not** encoded in Python:

- MCP path: configured in **Cursor**, **Claude Desktop**, or another MCP-capable IDE.
- Optional REPL: set `**OPENAI_VOICE_MODEL`** (`[docs/llm-and-clients.md](../docs/llm-and-clients.md)`).