"""
代码块组件。

提供 Python 语法高亮和 Copy/Edit/Execute 操作按钮。
"""

from __future__ import annotations

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QPlainTextEdit,
)
from PyQt5.QtCore import Qt, pyqtSignal, QRegularExpression
from PyQt5.QtGui import (
    QColor, QSyntaxHighlighter, QTextCharFormat, QTextDocument,
)

from src.core.config import ThemeColors as C


class PythonHighlighter(QSyntaxHighlighter):
    """Python 语法高亮器。"""

    def __init__(self, parent: QTextDocument | None = None):
        super().__init__(parent)
        self._rules: list[tuple[QRegularExpression, QTextCharFormat]] = []

        keyword_fmt = QTextCharFormat()
        keyword_fmt.setForeground(QColor(C.CODE_KEYWORD))
        keywords = [
            "import", "from", "def", "class", "if", "elif", "else",
            "for", "while", "return", "yield", "try", "except",
            "finally", "with", "as", "in", "not", "and", "or",
            "is", "None", "True", "False", "lambda", "pass",
            "break", "continue", "raise", "global", "nonlocal",
        ]
        for kw in keywords:
            self._rules.append(
                (QRegularExpression(rf"\b{kw}\b"), keyword_fmt)
            )

        string_fmt = QTextCharFormat()
        string_fmt.setForeground(QColor(C.CODE_STRING))
        self._rules.append((QRegularExpression(r"'[^']*'"), string_fmt))
        self._rules.append((QRegularExpression(r'"[^"]*"'), string_fmt))

        number_fmt = QTextCharFormat()
        number_fmt.setForeground(QColor(C.CODE_NUMBER))
        self._rules.append(
            (QRegularExpression(r"\b\d+\.?\d*\b"), number_fmt)
        )

        func_fmt = QTextCharFormat()
        func_fmt.setForeground(QColor(C.CODE_FUNCTION))
        self._rules.append(
            (QRegularExpression(r"\b\w+(?=\()"), func_fmt)
        )

        comment_fmt = QTextCharFormat()
        comment_fmt.setForeground(QColor(C.CODE_COMMENT))
        self._rules.append(
            (QRegularExpression(r"#[^\n]*"), comment_fmt)
        )

    def highlightBlock(self, text: str) -> None:
        for pattern, fmt in self._rules:
            match_iter = pattern.globalMatch(text)
            while match_iter.hasNext():
                match = match_iter.next()
                self.setFormat(
                    match.capturedStart(), match.capturedLength(), fmt
                )


class CodeBlockWidget(QWidget):
    """代码块组件，含 Copy/Edit/Execute 按钮。"""

    execute_requested = pyqtSignal(str)
    edit_requested = pyqtSignal(str)

    def __init__(self, code: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self._code = code
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._editor = QPlainTextEdit()
        self._editor.setReadOnly(True)
        self._editor.setPlainText(self._code)
        self._editor.setStyleSheet(f"""
            QPlainTextEdit {{
                background-color: {C.CODE_BG};
                color: {C.TEXT_PRIMARY};
                border: none;
                border-radius: 6px;
                padding: 12px;
                font-family: "Consolas", "JetBrains Mono", monospace;
                font-size: 13px;
            }}
        """)
        self._highlighter = PythonHighlighter(self._editor.document())
        layout.addWidget(self._editor)

        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(8, 4, 8, 8)
        btn_layout.addStretch()

        btn_style = f"""
            QPushButton {{
                background: transparent;
                color: {C.BUTTON_TEXT};
                border: none;
                font-size: 12px;
                padding: 4px 10px;
            }}
            QPushButton:hover {{ color: #FFFFFF; }}
        """

        self._btn_copy = QPushButton("Copy")
        self._btn_copy.setStyleSheet(btn_style)
        self._btn_copy.clicked.connect(self._on_copy)

        self._btn_edit = QPushButton("Edit")
        self._btn_edit.setStyleSheet(btn_style)
        self._btn_edit.clicked.connect(self._on_edit)

        self._btn_execute = QPushButton("Execute")
        self._btn_execute.setStyleSheet(btn_style)
        self._btn_execute.clicked.connect(self._on_execute)

        btn_layout.addWidget(self._btn_copy)
        btn_layout.addWidget(self._btn_edit)
        btn_layout.addWidget(self._btn_execute)
        layout.addLayout(btn_layout)

        self.setStyleSheet(
            f"CodeBlockWidget {{ background-color: {C.CODE_BG}; "
            f"border-radius: 6px; }}"
        )

    def set_code(self, code: str) -> None:
        self._code = code
        self._editor.setPlainText(code)

    def get_code(self) -> str:
        return self._code

    def _on_copy(self) -> None:
        from PyQt5.QtWidgets import QApplication
        QApplication.clipboard().setText(self._code)

    def _on_edit(self) -> None:
        self._editor.setReadOnly(False)
        self._editor.setFocus()
        self.edit_requested.emit(self._code)

    def _on_execute(self) -> None:
        self.execute_requested.emit(self._editor.toPlainText())
