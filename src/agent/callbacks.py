"""Qt 回调处理器 — 将 LangChain 事件桥接到 Qt 信号。"""

from __future__ import annotations

from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from PyQt5.QtCore import QObject, pyqtSignal

from src.core.logging import get_logger

logger = get_logger("agent.callbacks")


class QtCallbackHandler(BaseCallbackHandler, QObject):
    """LangChain → Qt 信号桥接回调。"""

    thinking_started = pyqtSignal(str)
    thinking_step = pyqtSignal(str, str)  # (tool_name, tool_input)
    tool_finished = pyqtSignal(str, str)  # (tool_name, observation)
    answer_ready = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    token_streamed = pyqtSignal(str)

    def __init__(self) -> None:
        BaseCallbackHandler.__init__(self)
        QObject.__init__(self)

    def on_agent_action(self, action: Any, **kwargs: Any) -> None:
        tool_name = getattr(action, "tool", "unknown")
        tool_input = str(getattr(action, "tool_input", ""))
        logger.debug("Agent 动作: %s(%s)", tool_name, tool_input)
        self.thinking_step.emit(tool_name, tool_input)

    def on_tool_end(self, output: str, **kwargs: Any) -> None:
        logger.debug("工具完成: %s", output[:200])
        self.tool_finished.emit("", output)

    def on_tool_error(self, error: BaseException, **kwargs: Any) -> None:
        error_msg = str(error)
        logger.error("工具错误: %s", error_msg)
        self.error_occurred.emit(error_msg)

    def on_llm_new_token(self, token: str, **kwargs: Any) -> None:
        self.token_streamed.emit(token)

    def on_llm_error(self, error: BaseException, **kwargs: Any) -> None:
        error_msg = str(error)
        logger.error("LLM 错误: %s", error_msg)
        self.error_occurred.emit(error_msg)

    def on_agent_finish(self, finish: Any, **kwargs: Any) -> None:
        output = str(getattr(finish, "return_values", {}).get("output", ""))
        logger.info("Agent 完成: %s", output[:200])
        self.answer_ready.emit(output)
