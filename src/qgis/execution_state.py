"""执行状态机 — PENDING → VALIDATING → RUNNING → SUCCESS / FAILED。"""

from __future__ import annotations

from enum import Enum, auto

from src.core.logging import get_logger

logger = get_logger("qgis.execution_state")


class ExecutionStatus(Enum):
    """执行状态枚举。"""
    PENDING = auto()
    VALIDATING = auto()
    RUNNING = auto()
    SUCCESS = auto()
    FAILED = auto()
    CANCELLED = auto()


class ExecutionStateMachine:
    """执行状态机。"""

    _VALID_TRANSITIONS: dict[ExecutionStatus, frozenset[ExecutionStatus]] = {
        ExecutionStatus.PENDING: frozenset({ExecutionStatus.VALIDATING, ExecutionStatus.CANCELLED}),
        ExecutionStatus.VALIDATING: frozenset({ExecutionStatus.RUNNING, ExecutionStatus.FAILED, ExecutionStatus.CANCELLED}),
        ExecutionStatus.RUNNING: frozenset({ExecutionStatus.SUCCESS, ExecutionStatus.FAILED, ExecutionStatus.CANCELLED}),
        ExecutionStatus.SUCCESS: frozenset(),
        ExecutionStatus.FAILED: frozenset(),
        ExecutionStatus.CANCELLED: frozenset(),
    }

    def __init__(self) -> None:
        self._status = ExecutionStatus.PENDING
        self._history: list[tuple[ExecutionStatus, ExecutionStatus]] = []

    @property
    def status(self) -> ExecutionStatus:
        return self._status

    def transition(self, new_status: ExecutionStatus) -> bool:
        """尝试状态转换。"""
        allowed = self._VALID_TRANSITIONS.get(self._status, frozenset())
        if new_status not in allowed:
            logger.warning("非法状态转换: %s → %s", self._status.name, new_status.name)
            return False

        old_status = self._status
        self._status = new_status
        self._history.append((old_status, new_status))
        logger.info("状态转换: %s → %s", old_status.name, new_status.name)
        return True

    @property
    def is_terminal(self) -> bool:
        """是否为终态。"""
        return self._status in (ExecutionStatus.SUCCESS, ExecutionStatus.FAILED, ExecutionStatus.CANCELLED)

    @property
    def history(self) -> list[tuple[ExecutionStatus, ExecutionStatus]]:
        return list(self._history)
