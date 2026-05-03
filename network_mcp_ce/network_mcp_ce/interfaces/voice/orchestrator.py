"""Hosted OpenAI-compatible tool calling (parity with MCP server).

See ``docs/llm-and-clients.md`` for how ChatGPT, Claude (via MCP), Gemini, etc.
compose with this assistant.
"""

from __future__ import annotations

import json
import pathlib
from typing import Any

from network_mcp_ce import handlers


def _schemas() -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": "list_devices",
                "description": "Return inventory metadata from devices.yaml",
                "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "bgp_show_summary",
                "description": "Show BGP ipv4 summary for inventory device id",
                "parameters": {
                    "type": "object",
                    "properties": {"device_id": {"type": "string"}},
                    "required": ["device_id"],
                    "additionalProperties": False,
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "bgp_show_neighbors",
                "description": "BGP neighbor details output",
                "parameters": {
                    "type": "object",
                    "properties": {"device_id": {"type": "string"}},
                    "required": ["device_id"],
                    "additionalProperties": False,
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "bgp_show_routes",
                "description": "BGP table excerpt (optional IPv4 prefix filter appended after show)",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "device_id": {"type": "string"},
                        "prefix": {"type": ["string", "null"]},
                    },
                    "required": ["device_id"],
                    "additionalProperties": False,
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "run_ping",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "target": {"type": "string"},
                        "count": {"type": ["integer", "null"]},
                    },
                    "required": ["target"],
                    "additionalProperties": False,
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "run_traceroute",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "target": {"type": "string"},
                        "max_hops": {"type": ["integer", "null"]},
                    },
                    "required": ["target"],
                    "additionalProperties": False,
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "http_check",
                "parameters": {
                    "type": "object",
                    "properties": {"url": {"type": "string"}},
                    "required": ["url"],
                    "additionalProperties": False,
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "bgp_stage_neighbor_change",
                "description": (
                    "Stage BGP neighbor edits; returns confirmation token requiring human approve"
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "device_id": {"type": "string"},
                        "local_as": {"type": "integer"},
                        "neighbor_ip": {"type": "string"},
                        "remote_as": {"type": "integer"},
                        "description": {"type": ["string", "null"]},
                    },
                    "required": ["device_id", "local_as", "neighbor_ip", "remote_as"],
                    "additionalProperties": False,
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "bgp_apply_draft",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "draft_id": {"type": "string"},
                        "confirm_token": {"type": "string"},
                    },
                    "required": ["draft_id", "confirm_token"],
                    "additionalProperties": False,
                },
            },
        },
    ]


def _dispatch(name: str, args: dict[str, Any]) -> dict[str, Any]:
    try:
        if name == "list_devices":
            return handlers.invoke_list_devices()
        if name == "bgp_show_summary":
            return handlers.invoke_bgp_show_summary(args["device_id"])
        if name == "bgp_show_neighbors":
            return handlers.invoke_bgp_show_neighbors(args["device_id"])
        if name == "bgp_show_routes":
            pref = args.get("prefix") or None
            return handlers.invoke_bgp_show_routes(args["device_id"], prefix=pref)
        if name == "run_ping":
            return handlers.invoke_ping(args["target"], count=args.get("count"))
        if name == "run_traceroute":
            return handlers.invoke_traceroute(args["target"], max_hops=args.get("max_hops"))
        if name == "http_check":
            return handlers.invoke_http_check(args["url"])
        if name == "bgp_stage_neighbor_change":
            return handlers.invoke_bgp_stage_neighbor(**args)
        if name == "bgp_apply_draft":
            return handlers.invoke_bgp_apply_draft(
                draft_id=args["draft_id"], confirm_token=args["confirm_token"]
            )
        return handlers.fmt_error("unknown_tool", f"No handler for {name!r}")
    except KeyError as e:
        return handlers.fmt_error("invalid_tool_args", f"Missing argument {e!r}")


def run_openai_voice_session(
    *,
    voice_out: bool = True,
    system_prompt_path: str | None = None,
) -> None:
    """Blocking REPL: OpenAI-native tool calling into the shared handler layer.

    Use environment variable ``OPENAI_VOICE_MODEL`` to pick ChatGPT-class models (:code:`gpt-4o-mini`,
    :code:`gpt-4o`, …). Prefer **Cursor + MCP** when you want **Claude**, **Gemini**,
    or other models the IDE routes — no OpenAI SDK required on path A.

    Alternative entry name: ``run_voice_llm_session`` (same function).
    """

    from network_mcp_ce.interfaces.voice.llm_config import require_openai_voice_client
    from network_mcp_ce.interfaces.voice.stt import read_line
    from network_mcp_ce.interfaces.voice.tts import speak_maybe

    client, model = require_openai_voice_client()
    schemas = _schemas()

    system_default = (
        "You assist network engineers running BGP tooling. Prefer calling list_devices to "
        "discover canonical device_id values rather than guessing. "
        "For configuration ALWAYS stage first with bgp_stage_neighbor_change, narrate preview, "
        "require human confirmation with draft_id plus confirm_token, then bgp_apply_draft."
    )

    msgs: list[dict[str, Any]] = [{"role": "system", "content": system_default}]

    if system_prompt_path:
        pp = pathlib.Path(system_prompt_path)
        if pp.is_file():
            msgs[0]["content"] = pp.read_text(encoding="utf-8")

    speak_maybe(
        "Voice REPL provider=openai; model={}; type quit to exit.".format(model),
        voice_out,
    )

    try:
        while True:
            user_text = read_line("You> ").strip()
            if not user_text:
                continue
            if user_text.lower() in {"exit", "quit"}:
                speak_maybe("Goodbye.", voice_out)
                break
            msgs.append({"role": "user", "content": user_text})

            finished_user_turn = False
            for _ in range(12):
                rsp = client.chat.completions.create(
                    model=model,
                    messages=msgs,
                    tools=schemas,
                    tool_choice="auto",
                )
                assistant_message = rsp.choices[0].message
                tc_list = getattr(assistant_message, "tool_calls", None)

                if tc_list:
                    record: dict[str, Any] = {
                        "role": "assistant",
                        "tool_calls": [
                            {
                                "id": tc.id,
                                "type": getattr(tc, "type", None) or "function",
                                "function": {
                                    "name": tc.function.name,
                                    "arguments": tc.function.arguments or "{}",
                                },
                            }
                            for tc in tc_list
                        ],
                    }
                    content_piece = getattr(assistant_message, "content", None)
                    if content_piece:
                        record["content"] = content_piece
                    msgs.append(record)
                    for tc in tc_list:
                        args_raw = tc.function.arguments or "{}"
                        try:
                            parsed = json.loads(args_raw)
                        except json.JSONDecodeError:
                            parsed = {}
                        if not isinstance(parsed, dict):
                            parsed = {}
                        outcome = _dispatch(tc.function.name, parsed)
                        msgs.append(
                            {
                                "role": "tool",
                                "tool_call_id": tc.id,
                                "content": json.dumps(outcome),
                            },
                        )
                    continue

                final_txt = getattr(assistant_message, "content", None) or ""
                msgs.append({"role": "assistant", "content": final_txt})
                speak_maybe(final_txt.strip() or "(no assistant text)", voice_out)
                finished_user_turn = True
                break

            if not finished_user_turn:
                hint = "(tool-loop limit exceeded; narrowing question may help)."
                msgs.append({"role": "assistant", "content": hint})
                speak_maybe(hint, voice_out)

    except KeyboardInterrupt:
        speak_maybe("Interrupted.", voice_out)


# Alias underscores that this path can grow beyond OpenAI someday.
run_voice_llm_session = run_openai_voice_session
