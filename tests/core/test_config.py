from __future__ import annotations

from src.core import config as config_module
from src.core.config import LLMConfig


def test_llm_temperature_defaults_to_point_four(monkeypatch) -> None:
    monkeypatch.delenv("GEOFABRIC_LLM_TEMPERATURE", raising=False)
    assert LLMConfig().temperature == 0.4


def test_llm_temperature_environment_override_and_clamp(monkeypatch) -> None:
    monkeypatch.setenv("GEOFABRIC_LLM_TEMPERATURE", "1.25")
    assert LLMConfig().temperature == 1.25
    monkeypatch.setenv("GEOFABRIC_LLM_TEMPERATURE", "9")
    assert LLMConfig().temperature == 2.0
    monkeypatch.setenv("GEOFABRIC_LLM_TEMPERATURE", "-3")
    assert LLMConfig().temperature == 0.0


def test_create_chat_model_uses_centralized_settings(monkeypatch) -> None:
    from src.agent import llm as llm_module

    captured: dict[str, object] = {}

    class FakeChatOpenAI:
        def __init__(self, **kwargs: object) -> None:
            captured.update(kwargs)

    monkeypatch.setattr(llm_module, "ChatOpenAI", FakeChatOpenAI)
    settings = LLMConfig(
        provider="test",
        api_key="secret",
        base_url="https://example.invalid/v1",
        model="model-a",
        model_mini="model-mini",
        temperature=0.4,
        timeout=37,
        max_tokens=1234,
        max_iterations=7,
        streaming=False,
    )
    model = llm_module.create_chat_model(settings)

    assert isinstance(model, FakeChatOpenAI)
    assert captured == {
        "model": "model-a",
        "api_key": "secret",
        "base_url": "https://example.invalid/v1",
        "temperature": 0.4,
        "timeout": 37,
        "max_tokens": 1234,
        "streaming": False,
    }


def teardown_module() -> None:
    config_module.reset_config()
