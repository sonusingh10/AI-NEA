"""CLI entry wiring optional OpenAI conversational loop."""

from __future__ import annotations

import argparse

from network_mcp_ce.interfaces.voice.orchestrator import run_openai_voice_session


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Network MCP CE stdin REPL backed by ChatGPT(OpenAI Chat Completions) tools. "
            "For MCP+Claude/other models prefer Cursor/MCP instead (see docs/llm-and-clients.md)."
        ),
    )
    parser.add_argument("--no-tts", action="store_true", help="Skip OS TTS shortcuts")
    parser.add_argument("--system-file", dest="system_file", default=None)
    ns = parser.parse_args()
    run_openai_voice_session(voice_out=not ns.no_tts, system_prompt_path=ns.system_file)
