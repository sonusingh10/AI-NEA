"""Voice / console LLM configuration (optional path only).

The MCP server does **not** embed an LLM: any client that speaks MCP (Cursor,
Claude Desktop, VS Code extensions, etc.) can attach **ChatGPT**, **Claude**,
**Gemini** (via a bridge), or **local** models, depending on what that client
supports.

This module centralizes settings for the optional ``network-mcp-ce-voice``
REPL, which today uses the OpenAI Python SDK (ChatGPT-class models with
function/tool calling). Swapping the hosted model is done with environment
variables — no code changes.

To add Anthropic, Google, or Ollama here later, introduce a small adapter
(behind ``VOICE_LLM_PROVIDER``) that maps the same tool schema to that vendor's
HTTP API; keep calling :mod:`network_mcp_ce.handlers`.
"""

from __future__ import annotations

import os


def voice_llm_provider() -> str:
    """Registered provider key for the voice REPL."""
    return os.environ.get("VOICE_LLM_PROVIDER", "openai").strip().lower()


def voice_openai_chat_model() -> str:
    """ChatGPT-compatible model id (``gpt-4o``, ``gpt-4o-mini``, ``o3-mini``, …)."""

    return os.environ.get("OPENAI_VOICE_MODEL", "gpt-4o-mini").strip()


def require_openai_voice_client():
    """Return ``(OpenAI, model_id)`` for the voice/console loop."""

    if voice_llm_provider() != "openai":
        raise RuntimeError(
            f'VOICE_LLM_PROVIDER={voice_llm_provider()!r} is not implemented yet; '
            "only `openai` is wired. Add another provider in llm_config.py or set "
            "VOICE_LLM_PROVIDER=openai.",
        )

    try:
        from openai import OpenAI
    except ImportError as e:
        raise RuntimeError('Install extras: pip install ".[voice]"') from e

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is required when VOICE_LLM_PROVIDER=openai "
            "(ChatGPT/API account).",
        )

    client = OpenAI(api_key=api_key)
    model = voice_openai_chat_model()
    return client, model
