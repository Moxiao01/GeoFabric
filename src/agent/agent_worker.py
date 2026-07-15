"""AgentWorker — QThread 连接 Chat 面板执行 Agent 推理。"""

from __future__ import annotations

from typing import Any

from PyQt5.QtCore import QThread, pyqtSignal

from src.core.logging import get_logger

logger = get_logger("agent.worker")


class AgentWorker(QThread):
    """Agent 推理 QThread Worker。"""

    thinking = pyqtSignal(str, str)   # (tool_name, tool_input)
    progress = pyqtSignal(str)         # 进度消息
    result = pyqtSignal(str)           # 最终回答
    error = pyqtSignal(str)            # 错误消息
    code_generated = pyqtSignal(str)   # 生成的代码

    def __init__(self, executor: Any, user_input: str, parent=None) -> None:
        super().__init__(parent)
        self._executor = executor
        self._user_input = user_input
        self._cancelled = False

    def run(self) -> None:
        logger.info("AgentWorker 开始: %s", self._user_input[:100])
        self.progress.emit("正在思考...")

        try:
            if self._cancelled:
                return

            result = self._executor.invoke({"input": self._user_input})

            if self._cancelled:
                return

            # 先发射推理步骤，再发射最终结果
            intermediate = result.get("intermediate_steps", [])
            for step in intermediate:
                if len(step) >= 2:
                    action = step[0]
                    tool_name = getattr(action, "tool", "")
                    tool_input = str(getattr(action, "tool_input", ""))
                    self.thinking.emit(tool_name, tool_input)
                    self.tool_result.emit(str(step[1]))

            output = result.get("output", "")
            self.result.emit(output)

        except Exception as e:
            logger.error("AgentWorker 异常: %s", e)
            self.error.emit(str(e))

    def cancel(self) -> None:
        self._cancelled = True
