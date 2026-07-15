"""类型化错误体系。"""

from __future__ import annotations


class GeoFabricError(Exception):
    """所有 GeoFabric 异常的基类。"""

    def __init__(self, message: str, *, details: dict[str, object] | None = None) -> None:
        super().__init__(message)
        self.details = details or {}


class QGISNotFoundError(GeoFabricError):
    """QGIS 运行时未找到。"""


class QGISInitError(GeoFabricError):
    """QGIS 初始化失败。"""


class AlgorithmNotFoundError(GeoFabricError):
    """请求的 QGIS 算法不存在。"""


class ExecutionError(GeoFabricError):
    """代码执行失败。"""

    def __init__(
        self,
        message: str,
        *,
        code: str = "",
        stderr: str = "",
        details: dict[str, object] | None = None,
    ) -> None:
        super().__init__(message, details=details)
        self.code = code
        self.stderr = stderr


class SandboxViolationError(GeoFabricError):
    """沙箱安全违规 — 检测到危险代码。"""

    def __init__(self, message: str, *, violation: str = "") -> None:
        super().__init__(message, details={"violation": violation})
        self.violation = violation


# Backward-compatible name used by the sandbox API.
SandboxViolation = SandboxViolationError


class ExecutionTimeoutError(GeoFabricError):
    """执行超时。"""

    def __init__(self, message: str, *, timeout_seconds: int = 0) -> None:
        super().__init__(message, details={"timeout_seconds": timeout_seconds})
        self.timeout_seconds = timeout_seconds


class ResourceLimitError(GeoFabricError):
    """资源限制超出 (内存/磁盘)。"""


class ConfigError(GeoFabricError):
    """配置错误。"""


class IntentParsingError(GeoFabricError):
    """意图解析失败。"""


class ChainError(GeoFabricError):
    """LangChain 链执行错误。"""
