"""资源限制测试 — 验证超时和资源控制。"""

from __future__ import annotations

import time

import pytest

from src.qgis.resource_limiter import ResourceLimiter, ResourceLimits


class TestResourceLimiter:
    """资源限制器测试。"""

    def test_initial_state(self) -> None:
        limiter = ResourceLimiter()
        assert not limiter.timed_out
        assert limiter.elapsed_seconds == 0.0

    def test_elapsed_tracking(self) -> None:
        limiter = ResourceLimiter()
        limiter.start()
        time.sleep(0.1)
        assert limiter.elapsed_seconds > 0.05
        limiter.stop()

    def test_timeout_triggers(self) -> None:
        limits = ResourceLimits(timeout_seconds=1)
        limiter = ResourceLimiter(limits)
        limiter.start()
        time.sleep(1.2)
        assert limiter.timed_out
        limiter.stop()

    def test_stop_prevents_timeout(self) -> None:
        limits = ResourceLimits(timeout_seconds=1)
        limiter = ResourceLimiter(limits)
        limiter.start()
        time.sleep(0.3)
        limiter.stop()
        time.sleep(1.0)
        # 已 stop，不应触发超时
        assert not limiter.timed_out

    def test_custom_limits(self) -> None:
        limits = ResourceLimits(max_memory_mb=2048, max_cpu_cores=4, timeout_seconds=60)
        limiter = ResourceLimiter(limits)
        assert limiter.limits.max_memory_mb == 2048
        assert limiter.limits.max_cpu_cores == 4
        assert limiter.limits.timeout_seconds == 60
