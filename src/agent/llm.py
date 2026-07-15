"""Shared construction of OpenAI-compatible chat models."""

from __future__ import annotations

from langchain_openai import ChatOpenAI

from src.core.config import LLMConfig, get_config


def create_chat_model(
    config: LLMConfig | None = None,
    *,
    model: str | None = None,
    streaming: bool | None = None,
) -> ChatOpenAI:
    """Create a ChatOpenAI client from the centralized provider configuration."""
    settings = config or get_config().llm
    return ChatOpenAI(
        model=model or settings.model,
        api_key=settings.api_key or "not-configured",
        base_url=settings.base_url,
        temperature=settings.temperature,
        timeout=settings.timeout,
        max_tokens=settings.max_tokens,
        streaming=settings.streaming if streaming is None else streaming,
    )
