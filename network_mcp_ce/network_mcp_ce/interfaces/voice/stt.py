"""Speech-to-text utilities (minimal; prefers OpenAI when installed)."""

from __future__ import annotations

import os
import pathlib


def transcribe_mic_or_file(path_str: str | None = None) -> str:
    """Return transcript from WAV/MP3 file using OpenAI API, stdio fallback."""

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()

    candidate = pathlib.Path(path_str) if path_str else None

    try:
        from openai import OpenAI

        if api_key and candidate and candidate.is_file():
            client = OpenAI(api_key=api_key)
            with candidate.open("rb") as fh:
                tr = client.audio.transcriptions.create(
                    model=os.environ.get("OPENAI_VOICE_STT_MODEL", "whisper-1"),
                    file=fh,
                )
            text = getattr(tr, "text", None) or str(tr)
            return text.strip()

    except ImportError:
        pass

    if path_str:
        raise RuntimeError(
            "Install `.[voice]` plus OPENAI_API_KEY for file transcription.",
        )

    prompt = (
        "(Voice/simple mode — type your question.) "
        "Transcript> "
    )
    return input(prompt).strip()


def read_line(prompt: str = "Question> ") -> str:
    return input(prompt).strip()
