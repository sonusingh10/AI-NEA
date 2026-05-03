import pytest

from network_mcp_ce.interfaces.voice import llm_config


def test_default_voice_provider_is_openai(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VOICE_LLM_PROVIDER", raising=False)
    assert llm_config.voice_llm_provider() == "openai"


def test_voice_model_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_VOICE_MODEL", "gpt-4o")
    monkeypatch.delenv("VOICE_LLM_PROVIDER", raising=False)
    assert llm_config.voice_openai_chat_model() == "gpt-4o"


def test_non_openai_provider_raises_on_client_build(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VOICE_LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    with pytest.raises(RuntimeError, match="not implemented"):
        llm_config.require_openai_voice_client()
