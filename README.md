# AI-NEA — AI Network Engineer Assistance

Personal / open toolkit for **AI-assisted network engineering**: Model Context Protocol (MCP) servers, vendor-neutral automation hooks, and docs so you can plug in **ChatGPT, Claude, Gemini-router, or local models** from your favorite client—without locking the stack to one LLM vendor.

## What’s in this repo

| Path | Description |
|------|-------------|
| [**`network_mcp_ce/`**](./network_mcp_ce/) | **`network-mcp-ce`** — Python package: LLM-agnostic **MCP** tools for **BGP** show/configure and gated diagnostics (Cisco IOS/IOS-XE & NX-OS first), via **Netmiko** over SSH. Optional **OpenAI-backed voice REPL** shares the same handlers. |

## Highlights

- **MCP-first**: Run the stdio MCP server from Cursor, Claude Desktop, VS Code MCP, or any compliant host.
- **Safety-minded**: Staged BGP changes use **`confirm_token`** verification; diagnostics are allow-listed; audit logging supported.
- **Configurable**: Device inventory and YAML app config; environment variables for SSH and paths (see package README).

## Quick start

```bash
git clone https://github.com/sonusingh10/AI-NEA.git
cd AI-NEA/network_mcp_ce
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Copy templates and set secrets **locally** (never commit real credentials):

```bash
cp devices.example.yaml devices.yaml
cp config.example.yaml network_mcp_ce_config.yaml
# Optional: cp .env.example .env  — keep .env out of version control
```

Run the MCP server:

```bash
python -m network_mcp_ce
# or: network-mcp-ce-server
```

Full tool list, MCP client wiring, ChatGPT routing, and voice extras: **[`network_mcp_ce/README.md`](./network_mcp_ce/README.md)**

## Requirements

- Python **≥ 3.11** (see `network_mcp_ce/pyproject.toml`)

## Security

- Do **not** commit `.env`, SSH keys, or production inventory with real passwords.
- Prefer **ssh-agent** or a secrets manager for operator credentials.

## First-time publish to GitHub

If the remote repository does not exist yet:

1. Open [github.com/new](https://github.com/new) (logged in as **sonusingh10**).
2. Repository name: **`AI-NEA`** · Public or Private · **Do not** add README / .gitignore / license (this repo already has them).
3. From your Mac, in this folder:

   ```bash
   cd /path/to/AI-NEA
   git remote add origin git@github.com:sonusingh10/AI-NEA.git   # skip if origin exists
   git push -u origin main
   ```

## Author

**Sonu Singh** — [github.com/sonusingh10](https://github.com/sonusingh10)

## License

See [LICENSE](./LICENSE) (MIT). Subcomponents keep their own headers where noted.
