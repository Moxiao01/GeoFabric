"""QThread executor for audited generated PyQGIS code.

The worker coordinates validation, execution state, timeout observation and
rollback of explicitly tracked output files.  QThread cancellation is
cooperative: a running QGIS Processing algorithm cannot be force-killed safely
inside the application process.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from PyQt5.QtCore import QThread, pyqtSignal

from src.core.config import CODE_EXEC_MAX_MEMORY, CODE_EXEC_TIMEOUT
from src.core.logging import get_logger
from src.qgis.cleanup import FileCleanup
from src.qgis.execution_state import ExecutionStateMachine, ExecutionStatus
from src.qgis.resource_limiter import ResourceLimiter, ResourceLimits
from src.qgis.sandbox import execute_in_sandbox

logger = get_logger("qgis.executor")


class ExecutionWorker(QThread):
    """Execute generated code without blocking the Qt UI thread.

    ``cleanup_paths`` must contain only outputs created by this execution. They
    are removed on validation/runtime failure, timeout or cancellation and are
    retained after success.
    """

    progress = pyqtSignal(str)
    result = pyqtSignal(object)  # SandboxResult
    error = pyqtSignal(str)
    status_changed = pyqtSignal(object)  # ExecutionStatus

    def __init__(
        self,
        code: str,
        parent=None,
        *,
        limits: ResourceLimits | None = None,
        cleanup_paths: Iterable[str | Path] = (),
    ) -> None:
        super().__init__(parent)
        self._code = code
        self._cancelled = False
        self._state = ExecutionStateMachine()
        self._limiter = ResourceLimiter(
            limits
            or ResourceLimits(
                max_memory_mb=CODE_EXEC_MAX_MEMORY,
                timeout_seconds=CODE_EXEC_TIMEOUT,
            )
        )
        self._cleanup = FileCleanup()
        for path in cleanup_paths:
            self._cleanup.track_dataset(path)

    @property
    def status(self) -> ExecutionStatus:
        return self._state.status

    @property
    def state_history(self) -> list[tuple[ExecutionStatus, ExecutionStatus]]:
        return self._state.history

    @property
    def elapsed_seconds(self) -> float:
        return self._limiter.elapsed_seconds

    @property
    def timed_out(self) -> bool:
        return self._limiter.timed_out

    def _transition(self, status: ExecutionStatus) -> None:
        if self._state.transition(status):
            self.status_changed.emit(status)

    def _finish_cancelled(self) -> None:
        self._transition(ExecutionStatus.CANCELLED)
        self._cleanup.cleanup()
        self.progress.emit("已取消")

    def _finish_failed(self, message: str) -> None:
        self._transition(ExecutionStatus.FAILED)
        self._cleanup.cleanup()
        self.progress.emit("执行失败")
        self.error.emit(message)

    def run(self) -> None:
        """QThread entry point."""
        logger.info("Worker execution started (code length: %d)", len(self._code))

        if self._cancelled:
            self._finish_cancelled()
            return

        self._transition(ExecutionStatus.VALIDATING)
        self.progress.emit("正在验证代码...")
        if not self._code.strip():
            self._finish_failed("待执行代码为空")
            return
        if self._cancelled:
            self._finish_cancelled()
            return

        self._transition(ExecutionStatus.RUNNING)
        self.progress.emit("正在执行...")
        self._limiter.start()
        try:
            sandbox_result = execute_in_sandbox(self._code)
        except Exception as exc:
            logger.exception("Worker execution raised an exception")
            self._limiter.stop()
            if self._cancelled:
                self._finish_cancelled()
            else:
                self._finish_failed(str(exc))
            return
        finally:
            self._limiter.stop()

        if self._cancelled:
            self._finish_cancelled()
            return
        if self._limiter.timed_out:
            self._finish_failed(
                f"执行超时（限制 {self._limiter.limits.timeout_seconds} 秒）；"
                "QGIS 算法已返回，但结果已回滚。"
            )
            return
        if not sandbox_result.success:
            self._finish_failed(sandbox_result.error or "执行失败")
            return

        self._transition(ExecutionStatus.SUCCESS)
        self._cleanup.commit()
        self.progress.emit("执行完成")
        self.result.emit(sandbox_result)

    def cancel(self) -> None:
        """Request cooperative cancellation.

        This flag is observed before and after the sandbox call. It deliberately
        does not call ``terminate()`` because forcibly stopping a QGIS thread can
        corrupt providers or the current project.
        """
        self._cancelled = True
        logger.info("Worker cancellation requested")
