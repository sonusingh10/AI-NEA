"""Lightweight spoken feedback for hands-free demos."""

from __future__ import annotations

import platform
import shutil
import subprocess


def _play_system_tts_audio(text_truncated: str) -> None:
    system = platform.system().lower()
    if system == "darwin" and shutil.which("say"):
        subprocess.run(["say", text_truncated], check=False)
    elif system == "linux":
        espeak = shutil.which("espeak")
        if espeak:
            subprocess.run([espeak, text_truncated], check=False)
        elif shutil.which("spd-say"):
            subprocess.run(["spd-say", text_truncated], check=False)


def speak_maybe(text: str, enabled_audio: bool) -> None:
    """Always prints transcript; optionally triggers OS-native TTS."""
    print(f"\n[assistant] {text}\n")
    if not enabled_audio:
        return
    _play_system_tts_audio(text[:4800])
