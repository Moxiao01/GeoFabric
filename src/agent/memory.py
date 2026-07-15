"""对话记忆管理。"""

from __future__ import annotations

from typing import Any

from langchain_classic.base_memory import BaseMemory
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from pydantic import Field

from src.core.logging import get_logger

logger = get_logger("agent.memory")

_DEFAULT_K = 10


class ChatMessageHistory:
    """内存中的聊天消息记录。"""

    def __init__(self) -> None:
        self.messages: list[BaseMessage] = []

    def add_user_message(self, content: str) -> None:
        self.messages.append(HumanMessage(content=content))

    def add_ai_message(self, content: str) -> None:
        self.messages.append(AIMessage(content=content))

    def clear(self) -> None:
        self.messages.clear()


class WindowConversationMemory(BaseMemory):
    """滑动窗口对话记忆。"""

    k: int = _DEFAULT_K
    memory_key: str = "chat_history"
    input_key: str = "input"
    output_key: str = "output"
    chat_memory: ChatMessageHistory = Field(default_factory=ChatMessageHistory)

    @property
    def memory_variables(self) -> list[str]:
        return [self.memory_key]

    def load_memory_variables(self, inputs: dict[str, Any]) -> dict[str, list[BaseMessage]]:
        return {self.memory_key: self.chat_memory.messages[-self.k * 2 :]}

    def save_context(self, inputs: dict[str, Any], outputs: dict[str, str]) -> None:
        input_value = inputs.get(self.input_key)
        output_value = outputs.get(self.output_key)
        if input_value is not None:
            self.chat_memory.add_user_message(str(input_value))
        if output_value is not None:
            self.chat_memory.add_ai_message(str(output_value))

    def clear(self) -> None:
        self.chat_memory.clear()


def create_memory(k: int = _DEFAULT_K) -> WindowConversationMemory:
    """创建滑动窗口对话记忆。"""
    memory = WindowConversationMemory(k=k)
    logger.info("对话记忆已创建 (k=%d)", k)
    return memory


def clear_memory(memory: WindowConversationMemory) -> None:
    """清空对话记忆。"""
    memory.clear()
    logger.info("对话记忆已清空")
