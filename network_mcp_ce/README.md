# network-mcp-ce (AI-NEA)

**LLM-agnostic** MCP tooling for BGP show/configure and gated diagnostics  
(Cisco IOS/IOS-XE + NX‑OS first).

- **Pick ChatGPT, Claude, Gemini-router, local models**, etc., in your **MCP client** — this package only exposes tools (no embedded LLM on the MCP path).
- Optional **voice/console REPL** uses the **OpenAI API** (`OPENAI_VOICE_MODEL`) with the **same handlers** as MCP.

Quick links: [LLM clients & ChatGPT wiring](docs/llm-and-clients.md) · [Vendor BGP adapters](docs/vendors.md) · [MCP config sample](examples/mcp-servers.sample.json)

## Two ways to talk to the same engine


| Path                 | What runs the LLM                      | Model choice                             |
| -------------------- | -------------------------------------- | ---------------------------------------- |
| **A. MCP (default)** | Cursor, Claude Desktop, VS Code MCP, … | UI / client settings (GPT‑4, Claude, …)  |
| **B. Voice REPL**    | `network-mcp-ce-voice`                 | `OPENAI_VOICE_MODEL` (ChatGPT-class API) |


```mermaid
flowchart TB
  subgraph client [Your choice of client]
    Cursor[Cursor]
    ClaudeHost[Claude_Desktop]
    VoiceRepl[network_mcp_ce_voice]
  end
  subgraph server [This repo]
    MCP[network_mcp_ce_MCP_stdio]
    Handlers[handlers_network_ops]
  end
  Cursor --> MCP
  ClaudeHost --> MCP
  VoiceRepl -->|OpenAI_SDK| Handlers
  MCP --> Handlers
  Handlers --> SSH[Netmiko_SSH]
```



## Quick start

```bash
cd network_mcp_ce
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp devices.example.yaml devices.yaml
cp config.example.yaml network_mcp_ce_config.yaml
# Optional: mirror .env.example into your secrets store—never commit real keys.
```

Set SSH credentials (or prefer ssh-agent):

- `NETWORK_USER`, optional `NETWORK_PASSWORD`, `NETWORK_SSH_PORT`, `NETWORK_SSH_TIMEOUT`

Optional paths:

- `NETWORK_DEVICES_PATH` — `devices.yaml`
- `NETWORK_MCP_CONFIG_PATH` — YAML app config (`config.example.yaml` template)

### Run the MCP server (stdio)

```bash
python -m network_mcp_ce
# or
network-mcp-ce-server
```

### Cursor / Claude / any MCP-aware IDE

Configure MCP to spawn the command **from your machine** — see **[examples/README.md](examples/README.md)** and `**examples/mcp-servers.sample.json`** (replace absolute paths).

**ChatGPT:** use Cursor model picker with GPT‑4 family, or Anthropic/other per your Org policy—the MCP server unchanged.  
**Claude:** use Claude Desktop MCP settings with the same stdio definition.

### Voice / ChatGPT-console helper (optional)

Uses **OpenAI Chat Completions + tools**, same semantics as MCP.

You can keep keys in a **local** `.env` in this directory (gitignored); load into your shell before running the voice command:

```bash
pip install -e ".[voice]"
set -a && source .env && set +a    # zsh/bash: exports OPENAI_API_KEY from .env
network-mcp-ce-voice               # `--no-tts` skips OS speech
```

Or set `OPENAI_API_KEY` manually. `OPENAI_VOICE_MODEL` defaults to `gpt-4o-mini` if unset.

Extend other providers inside `interfaces/voice/llm_config.py`; see `**docs/llm-and-clients.md**`.

### Example natural-language flows

Same prompts regardless of MCP host model vendor:

- “Call `list_devices` and BGP summary on `lab-edge-01`.”
- “Stage BGP neighbor … then I will confirm draft + token before apply.”
- “Ping an inventory MGNT IP permitted by diagnostics policy.”

## Tools (MCP)


| Tool                          | Purpose                                                |
| ----------------------------- | ------------------------------------------------------ |
| `list_devices`                | Inventory IDs and Netmiko `device_type`.               |
| `bgp_show_summary`            | BGP IPv4 unicast summary.                              |
| `bgp_show_neighbors`          | BGP neighbor detail.                                   |
| `bgp_show_routes`             | BGP excerpt; optional prefix.                          |
| `bgp_stage_neighbor_change`   | Renders CLI; returns `draft_id` + `**confirm_token**`. |
| `bgp_apply_draft`             | Push after validating token + verify `show`.           |
| `run_ping` / `run_traceroute` | Allowed targets only (inventory / YAML allowlists).    |
| `http_check`                  | HTTP(S) GET, redirects disabled, host allowlisted.     |


## Safety

- Config push requires `**confirm_token**` hashed server-side.  
- Diagnostics allow-listing enforced.  
- No passwords in YAML; prod should use vaults / SSO on the MCP client side.  
- Audit: `audit_log_path` in MCP config YAML.

## Extending

- BGP vendors → [docs/vendors.md](docs/vendors.md).  
- LLM posture → [docs/llm-and-clients.md](docs/llm-and-clients.md).

