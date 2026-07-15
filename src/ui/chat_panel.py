"""
右侧面板 — AI Agent Chat 视图。

消息流 + 快捷按钮 + 输入区域，支持用户气泡、Agent 回复、代码块、执行日志四种消息卡片。
连接 AgentWorker 后台线程执行 LangChain Agent 推理。
"""

from __future__ import annotations

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.core.config import ThemeColors as C
from src.core.logging import get_logger

logger = get_logger("ui.chat_panel")


class ChatPanel(QWidget):
    """AI Agent Chat 面板。"""

    message_sent = pyqtSignal(str)
    code_execute_requested = pyqtSignal(str)
    code_edit_requested = pyqtSignal(str)
    quick_action_triggered = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── 标题栏 ──
        title_bar = QWidget()
        title_bar.setStyleSheet(f"background-color: {C.PANEL_BG};")
        title_bar.setFixedHeight(40)
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(12, 0, 12, 0)

        title = QLabel("AI Agent Chat")
        title.setStyleSheet(f"""
            color: {C.TITLE_TEXT};
            font-size: 14px;
            font-weight: bold;
        """)
        title_layout.addWidget(title)
        title_layout.addStretch()
        root.addWidget(title_bar)

        # ── 消息流（滚动区域） ──
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet(f"""
            QScrollArea {{
                border: none;
                background-color: {C.WINDOW_BG};
            }}
        """)

        self._messages_container = QWidget()
        self._messages_container.setStyleSheet(f"background-color: {C.WINDOW_BG};")
        self._messages_layout = QVBoxLayout(self._messages_container)
        self._messages_layout.setContentsMargins(8, 8, 8, 8)
        self._messages_layout.setSpacing(6)
        self._messages_layout.addStretch()
        self._scroll.setWidget(self._messages_container)
        root.addWidget(self._scroll, 1)

        # ── 快捷按钮栏 ──
        shortcuts_bar = QWidget()
        shortcuts_bar.setStyleSheet(f"background-color: {C.PANEL_BG};")
        shortcuts_layout = QHBoxLayout(shortcuts_bar)
        shortcuts_layout.setContentsMargins(8, 4, 8, 4)
        shortcuts_layout.setSpacing(6)

        for label in ["加载数据", "缓冲区分析", "裁剪", "导出地图"]:
            btn = QPushButton(label)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    color: {C.TEXT_PRIMARY};
                    border: 1px solid {C.BUTTON_BORDER};
                    border-radius: 16px;
                    padding: 4px 14px;
                    font-size: 12px;
                }}
                QPushButton:hover {{
                    border-color: {C.BUTTON_HOVER_BORDER};
                    color: {C.TITLE_TEXT};
                }}
            """)
            btn.clicked.connect(
                lambda checked, action_label=label: self._on_quick_action(action_label)
            )
            shortcuts_layout.addWidget(btn)
        shortcuts_layout.addStretch()
        root.addWidget(shortcuts_bar)

        # ── 输入区域 ──
        input_bar = QWidget()
        input_bar.setStyleSheet(f"background-color: {C.PANEL_BG};")
        input_layout = QHBoxLayout(input_bar)
        input_layout.setContentsMargins(8, 8, 8, 8)
        input_layout.setSpacing(8)

        self._input = QTextEdit()
        self._input.setPlaceholderText("输入 GIS 操作指令... (Enter 发送, Shift+Enter 换行)")
        self._input.setFixedHeight(60)
        self._input.setStyleSheet(f"""
            QTextEdit {{
                background-color: {C.WINDOW_BG};
                color: {C.TEXT_PRIMARY};
                border: 1px solid {C.BORDER};
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 13px;
            }}
            QTextEdit:focus {{
                border-color: {C.TITLE_TEXT};
            }}
        """)
        input_layout.addWidget(self._input, 1)

        self._send_btn = QPushButton("发送")
        self._send_btn.setFixedSize(70, 60)
        self._send_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {C.TITLE_TEXT};
                color: {C.WINDOW_BG};
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: #E6B422;
            }}
            QPushButton:disabled {{
                background-color: {C.SEND_DISABLED_BG};
                color: {C.SEND_DISABLED_ICON};
            }}
        """)
        self._send_btn.clicked.connect(self._on_send)
        input_layout.addWidget(self._send_btn)
        root.addWidget(input_bar)

        # 欢迎消息
        self.append_agent_reply(
            "你好！我是 GeoFabric AI Agent。输入自然语言指令即可执行 GIS 操作，例如：\n\n"
            "• 加载 D:/data/roads.shp\n"
            "• 对道路图层创建 500 米缓冲区\n"
            "• 用研究区范围裁剪 DEM"
        )

    def _on_send(self) -> None:
        text = self._input.toPlainText().strip()
        if not text:
            return
        self._input.clear()
        self.append_user_message(text)
        self.message_sent.emit(text)

    def _on_quick_action(self, label: str) -> None:
        shortcuts = {
            "加载数据": "请帮我加载一个空间数据文件",
            "缓冲区分析": "对当前图层进行缓冲区分析",
            "裁剪": "用一个图层裁剪另一个图层",
            "导出地图": "将当前地图视图导出为 PDF",
        }
        text = shortcuts.get(label, label)
        self._input.setPlainText(text)
        self._on_send()

    # ── 公开接口 ──

    def append_user_message(self, text: str) -> None:
        """添加用户消息气泡。"""
        bubble = _MessageBubble(text, is_user=True)
        self._messages_layout.insertWidget(self._messages_layout.count() - 1, bubble)
        self._scroll_to_bottom()

    def append_agent_reply(self, text: str) -> None:
        """添加 Agent 回复。"""
        bubble = _MessageBubble(text, is_user=False)
        self._messages_layout.insertWidget(self._messages_layout.count() - 1, bubble)
        self._scroll_to_bottom()

    def append_thinking(self, tool_name: str, tool_input: str) -> None:
        """添加推理步骤提示。"""
        label = QLabel(f"🔧 调用工具: {tool_name}({tool_input[:80]}...)")
        label.setStyleSheet(f"""
            color: {C.TEXT_SECONDARY};
            font-size: 12px;
            font-style: italic;
            padding: 2px 8px;
        """)
        label.setWordWrap(True)
        self._messages_layout.insertWidget(self._messages_layout.count() - 1, label)
        self._scroll_to_bottom()

    def append_log(self, message: str, level: str = "INFO") -> None:
        """添加日志消息。"""
        colors = {
            "INFO": C.LOG_INFO,
            "OK": C.LOG_SUCCESS,
            "WARN": C.LOG_WARN,
            "ERROR": C.LOG_ERROR,
        }
        color = colors.get(level, C.LOG_INFO)
        label = QLabel(f"[{level}] {message}")
        label.setStyleSheet(f"""
            color: {color};
            font-size: 12px;
            padding: 2px 8px;
            font-family: Consolas, monospace;
        """)
        label.setWordWrap(True)
        self._messages_layout.insertWidget(self._messages_layout.count() - 1, label)
        self._scroll_to_bottom()

    def append_code_block(self, code: str) -> None:
        """添加代码块。"""
        from src.ui.code_block_widget import CodeBlockWidget

        block = CodeBlockWidget(code)
        self._messages_layout.insertWidget(self._messages_layout.count() - 1, block)
        self._scroll_to_bottom()

    def clear_messages(self) -> None:
        """清空所有消息。"""
        while self._messages_layout.count() > 1:
            item = self._messages_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def set_input_text(self, text: str) -> None:
        self._input.setPlainText(text)

    def _scroll_to_bottom(self) -> None:
        from PyQt5.QtCore import QTimer

        QTimer.singleShot(
            50,
            lambda: self._scroll.verticalScrollBar().setValue(
                self._scroll.verticalScrollBar().maximum()
            ),
        )


class _MessageBubble(QFrame):
    """消息气泡组件。"""

    def __init__(self, text: str, is_user: bool, parent: QWidget | None = None):
        super().__init__(parent)
        self._setup_ui(text, is_user)

    def _setup_ui(self, text: str, is_user: bool) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)

        label = QLabel(text)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        label.setMaximumWidth(320)

        if is_user:
            label.setStyleSheet(f"""
                background-color: {C.USER_BUBBLE_BG};
                color: {C.USER_BUBBLE_TEXT};
                border-radius: 12px;
                padding: 10px 14px;
                font-size: 13px;
            """)
            layout.addStretch()
            layout.addWidget(label)
        else:
            label.setStyleSheet(f"""
                background-color: {C.PANEL_BG};
                color: {C.AGENT_TEXT};
                border-radius: 12px;
                padding: 10px 14px;
                font-size: 13px;
            """)
            layout.addWidget(label)
            layout.addStretch()
