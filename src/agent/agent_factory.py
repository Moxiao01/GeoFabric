"""AgentExecutor 工厂 — 组装 LLM + Tools + Memory + Callbacks。

支持根据 SettingsDialog 配置的 provider 动态切换 LLM。
"""

from __future__ import annotations

import os
import warnings

warnings.filterwarnings(
    "ignore",
    message="`langchain-community` is being sunset.*",
    category=DeprecationWarning,
)

from langchain_classic.agents import AgentExecutor, create_react_agent
from src.agent.llm import create_chat_model

from src.agent.callbacks import QtCallbackHandler
from src.agent.memory import WindowConversationMemory, create_memory
from src.agent.prompts.system_prompt import SYSTEM_PROMPT
from src.agent.prompts.react_output_parser import ReActMultiActionOutputParser
from src.agent.tools.tiered_registry import TieredToolRegistry
from src.core.config import get_config
from src.core.logging import get_logger

logger = get_logger("agent.factory")


def _create_llm_from_provider(provider: str):
    """Create the configured OpenAI-compatible client.

    ``provider`` remains an explicit argument for backwards compatibility and for
    clear diagnostics; credentials, model, timeout and temperature all come from
    the centralized configuration.
    """
    config = get_config().llm
    if provider.lower() not in {"deepseek", "mimo", "openai", "ollama"}:
        raise ValueError(f"Unsupported LLM provider: {provider}")
    return create_chat_model(config)


class AgentFactory:
    """AgentExecutor 创建工厂。"""

    def __init__(self, callback: QtCallbackHandler | None = None) -> None:
        get_config()
        # 从环境变量读取当前 provider（SettingsDialog 保存时写入）
        provider = os.environ.get("GEOFABRIC_LLM_PROVIDER", "deepseek")
        self._provider = provider
        self._llm = _create_llm_from_provider(provider)
        self._registry = TieredToolRegistry()
        self._callback = callback or QtCallbackHandler()
        self._memory: WindowConversationMemory | None = None
        logger.info("AgentFactory 初始化 (provider=%s, model=%s)", provider, self._llm.model_name)

    def create(self, intent: str = "default") -> AgentExecutor:
        """创建 AgentExecutor。"""
        tools = self._registry.get_agent_tools(intent)
        memory = self._get_memory()

        agent = create_react_agent(
            llm=self._llm,
            tools=tools,
            prompt=SYSTEM_PROMPT,
            output_parser=ReActMultiActionOutputParser(),
            stop_sequence=False,
        )

        executor = AgentExecutor(
            agent=agent,
            tools=tools,
            memory=memory,
            callbacks=[self._callback],
            verbose=True,
            max_iterations=get_config().llm.max_iterations,
            handle_parsing_errors=True,
            return_intermediate_steps=True,
        )

        logger.info("AgentExecutor 已创建 (intent=%s, tools=%d)", intent, len(tools))
        return executor

    def _get_memory(self) -> WindowConversationMemory:
        if self._memory is None:
            self._memory = create_memory()
        return self._memory

    def clear_memory(self) -> None:
        if self._memory is not None:
            self._memory.clear()
            logger.info("Agent 记忆已清空")

    @property
    def callback(self) -> QtCallbackHandler:
        return self._callback

    @property
    def registry(self) -> TieredToolRegistry:
        return self._registry
