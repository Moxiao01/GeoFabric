"""资源限制器 — 内存/CPU/超时限制。"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass

from src.core.logging import get_logger

logger = get_logger("qgis.resource_limiter")


@dataclass(frozen=True)
class ResourceLimits:
    """资源限制配置。"""
    max_memory_mb: int = 4096
    max_cpu_cores: int = 2
    timeout_seconds: int = 300


class ResourceLimiter:
    """资源限制器。"""

    def __init__(self, limits: ResourceLimits | None = None) -> None:
        self._limits = limits or ResourceLimits()
        self._start_time: float = 0
        self._timer: threading.Timer | None = None
        self._timed_out = False

    def start(self) -> None:
        """开始计时。"""
        self._start_time = time.monotonic()
        self._timed_out = False
        self._timer = threading.Timer(self._limits.timeout_seconds, self._on_timeout)
        self._timer.daemon = True
        self._timer.start()
        logger.info("资源限制器启动 (超时: %ds)", self._limits.timeout_seconds)

    def stop(self) -> None:
        """停止计时。"""
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def _on_timeout(self) -> None:
        """超时回调。"""
        self._timed_out = True
        logger.warning("执行超时 (%ds)", self._limits.timeout_seconds)

    @property
    def timed_out(self) -> bool:
        return self._timed_out

    @property
    def elapsed_seconds(self) -> float:
        if self._start_time == 0:
            return 0.0
        return time.monotonic() - self._start_time

    @property
    def limits(self) -> ResourceLimits:
        return self._limits
