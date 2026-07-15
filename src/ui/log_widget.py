"""
Execution Log 组件。

可折叠的日志面板，支持分级着色。
"""

from __future__ import annotations

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton,
)
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QColor, QTextCharFormat, QTextCursor

from src.core.config import ThemeColors as C


class LogWidget(QWidget):
    """Execution Log 面板。"""

    clear_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._is_collapsed = False
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(8, 4, 8, 4)

        self._toggle_btn = QPushButton("▼")
        self._toggle_btn.setFixedWidth(20)
        self._toggle_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {C.TEXT_SECONDARY};
                border: none;
                font-size: 10px;
            }}
        """)
        self._toggle_btn.clicked.connect(self._toggle)

        title = QLabel("Execution Log")
        title.setStyleSheet(
            f"QLabel {{ color: {C.TEXT_SECONDARY}; font-size: 12px; }}"
        )

        clear_btn = QPushButton("Clear")
        clear_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {C.TEXT_SECONDARY};
                border: none;
                font-size: 11px;
            }}
            QPushButton:hover {{ color: {C.TEXT_PRIMARY}; }}
        """)
        clear_btn.clicked.connect(self._clear)

        header_layout.addWidget(self._toggle_btn)
        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(clear_btn)
        layout.addWidget(header)

        self._log_area = QPlainTextEdit()
        self._log_area.setReadOnly(True)
        self._log_area.setMaximumHeight(80)
        self._log_area.setMinimumHeight(40)
        self._log_area.setStyleSheet(f"""
            QPlainTextEdit {{
                background-color: transparent;
                color: {C.TEXT_PRIMARY};
                border: none;
                font-family: "Consolas", monospace;
                font-size: 12px;
            }}
        """)
        layout.addWidget(self._log_area)

    def append_log(self, message: str) -> None:
        """追加日志消息，根据前缀自动着色。"""
        if "[ERROR]" in message:
            color = C.LOG_ERROR
        elif "[WARN]" in message:
            color = C.LOG_WARN
        elif "[OK]" in message or "[DONE]" in message:
            color = C.LOG_SUCCESS
        else:
            color = C.LOG_INFO

        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))

        cursor = self._log_area.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.insertText(message + "\n", fmt)

        self._log_area.verticalScrollBar().setValue(
            self._log_area.verticalScrollBar().maximum()
        )

    def clear_log(self) -> None:
        self._log_area.clear()

    def _toggle(self) -> None:
        self._is_collapsed = not self._is_collapsed
        self._log_area.setVisible(not self._is_collapsed)
        self._toggle_btn.setText("▶" if self._is_collapsed else "▼")

    def _clear(self) -> None:
        self.clear_log()
        self.clear_requested.emit()
