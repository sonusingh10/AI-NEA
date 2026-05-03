# LLM clients & model choice (ChatGPT, Claude, others)

This assistant is deliberately split:

1. **The MCP server** (`network-mcp-ce-server`) exposes **BGP + diagnostics tools** only.
  It has **zero dependency on ChatGPT/OpenAI**. Any **MCP-compatible client** attaches **whatever LLM that client supports**.
2. **The optional voice / console helper** (`network-mcp-ce-voice`) wraps the **same Python handlers** with the **OpenAI Python SDK**, so you can pick **ChatGPT-class models** via `OPENAI_VOICE_MODEL`.

```mermaid
flowchart LR
  subgraph primary [Recommended]
    MCPClient[MCP_Client_Cursor_Claus]
    MCPSrv[network_mcp_ce_stdio]
    Handlers[handlers_network_ops]
    MCPClient --> MCPSrv --> Handlers
  end
  subgraph optional_voice [Optional]
    Repl[voice_REPL]
    OpenAIAPI[OpenAI_Chat_Completions_API]
    Repl --> OpenAIAPI --> Handlers
  end
  Handlers --> Netmiko[Netmiko_SSH]
```



## Path A: MCP plus your IDE model picker (recommended)


| Client              | How you choose the LLM                                      |
| ------------------- | ----------------------------------------------------------- |
| **Cursor**          | Model picker / Cursor settings (GPT-4 family, Claude, etc.) |
| **Claude Desktop**  | MCP Servers plus Anthropic models                           |
| **Other MCP hosts** | Whatever vendor models they bind to MCP tools               |


Swap models **without changing this codebase**: only MCP client UI or `.json` MCP config.

## Path B: `network-mcp-ce-voice` (ChatGPT-compatible API today)

Purpose: stdin text loop with OpenAI **tools** parity with MCP.

```bash
pip install -e ".[voice]"
export OPENAI_API_KEY=...
export OPENAI_VOICE_MODEL=gpt-4o-mini   # or gpt-4o, newer IDs as your org allows
export VOICE_LLM_PROVIDER=openai      # extend llm_config.py for more providers later
network-mcp-ce-voice
```

Extend `network_mcp_ce/interfaces/voice/llm_config.py` when you want **Anthropic** or **Gemini** inside this REPL; until then, use **Path A** for Claude-hosted models via Claude Desktop plus MCP.

## Shared design

BGP and diagnostics logic lives once in `**handlers.py`** / `**network_ops/**`.

- MCP: `mcp_server.py` invokes handlers.
- Voice REPL: `interfaces/voice/orchestrator.py` invokes the **same** handlers.

No duplicated command logic across LLM surfaces.