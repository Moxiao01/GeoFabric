"""结构化日志 + Qt 信号桥接。"""

from __future__ import annotations

import logging
import sys

from PyQt5.QtCore import QObject, pyqtSignal


class LogBridge(QObject):
    """Qt 信号桥接 — 将日志消息推送到 UI。"""

    message_logged = pyqtSignal(str, str)  # (level, formatted_message)

    _instance: LogBridge | None = None

    @classmethod
    def instance(cls) -> LogBridge:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance


class QtLogHandler(logging.Handler):
    """自定义日志 handler — 通过 Qt 信号转发到 UI。"""

    def __init__(self, bridge: LogBridge) -> None:
        super().__init__()
        self._bridge = bridge

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = self.format(record)
            self._bridge.message_logged.emit(record.levelname, msg)
        except Exception:
            self.handleError(record)


def setup_logging(level: str = "INFO") -> logging.Logger:
    """初始化日志系统。

    Returns:
        根 logger 实例。
    """
    logger = logging.getLogger("geofabric")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 控制台 handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Qt 信号 handler
    bridge = LogBridge.instance()
    qt_handler = QtLogHandler(bridge)
    qt_handler.setFormatter(formatter)
    logger.addHandler(qt_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """获取子 logger。"""
    return logging.getLogger(f"geofabric.{name}")
