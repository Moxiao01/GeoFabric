"""
GeoFabric 暗色主题样式表。

色值来自 PRD §5.1.1 高保真参考图。
"""

from src.core.config import ThemeColors as C


def load_dark_theme() -> str:
    """加载暗色主题 QSS 样式表。"""
    return f"""
    /* ===== 全局 ===== */
    QMainWindow, QWidget {{
        background-color: {C.WINDOW_BG};
        color: {C.TEXT_PRIMARY};
        font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
        font-size: 13px;
    }}

    /* ===== 菜单栏 ===== */
    QMenuBar {{
        background-color: {C.WINDOW_BG};
        border-bottom: 1px solid {C.BORDER};
        padding: 2px 0;
    }}
    QMenuBar::item {{
        padding: 4px 12px;
        color: {C.TEXT_PRIMARY};
    }}
    QMenuBar::item:selected {{
        background-color: {C.SELECTION_BG};
    }}
    QMenu {{
        background-color: {C.PANEL_BG};
        border: 1px solid {C.BORDER};
    }}
    QMenu::item {{
        padding: 6px 24px;
        color: {C.TEXT_PRIMARY};
    }}
    QMenu::item:selected {{
        background-color: {C.SELECTION_BG};
    }}

    /* ===== 工具栏 ===== */
    QToolBar {{
        background-color: {C.WINDOW_BG};
        border-bottom: 1px solid {C.BORDER};
        spacing: 4px;
        padding: 2px;
    }}
    QToolBar::separator {{
        width: 1px;
        background-color: {C.BORDER};
        margin: 4px 6px;
    }}
    QToolButton {{
        background-color: transparent;
        border: none;
        padding: 4px;
        border-radius: 3px;
    }}
    QToolButton:hover {{
        background-color: {C.SELECTION_BG};
    }}
    QToolButton:pressed {{
        background-color: {C.BORDER};
    }}

    /* ===== Dock 面板 ===== */
    QDockWidget {{
        titlebar-close-icon: none;
        titlebar-normal-icon: none;
        font-weight: bold;
    }}
    QDockWidget::title {{
        background-color: {C.PANEL_BG};
        color: {C.TITLE_TEXT};
        padding: 6px 10px;
        border-bottom: 1px solid {C.BORDER};
        font-size: 14px;
    }}

    /* ===== Tab Widget ===== */
    QTabWidget::pane {{
        border: none;
        background-color: {C.PANEL_BG};
    }}
    QTabBar::tab {{
        background-color: transparent;
        color: {C.TAB_INACTIVE};
        padding: 8px 16px;
        border: none;
        border-bottom: 2px solid transparent;
        font-size: 13px;
    }}
    QTabBar::tab:selected {{
        color: {C.TAB_ACTIVE};
        border-bottom: 2px solid {C.TAB_ACTIVE};
    }}
    QTabBar::tab:hover {{
        color: {C.TEXT_PRIMARY};
    }}
    QTabBar::close-button {{
        subcontrol-position: right;
        margin-left: 4px;
    }}

    /* ===== 树形视图 ===== */
    QTreeWidget, QTreeView {{
        background-color: {C.PANEL_BG};
        border: none;
        outline: none;
        color: {C.TEXT_PRIMARY};
    }}
    QTreeWidget::item, QTreeView::item {{
        padding: 4px 6px;
        border: none;
    }}
    QTreeWidget::item:selected, QTreeView::item:selected {{
        background-color: {C.SELECTION_BG};
    }}
    QTreeWidget::item:hover, QTreeView::item:hover {{
        background-color: {C.SELECTION_BG};
    }}

    /* ===== 复选框 ===== */
    QCheckBox {{
        spacing: 6px;
        color: {C.TEXT_PRIMARY};
    }}
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border: 1px solid {C.CHECKBOX_UNCHECKED};
        border-radius: 3px;
        background-color: transparent;
    }}
    QCheckBox::indicator:checked {{
        background-color: {C.CHECKBOX_CHECKED};
        border-color: {C.CHECKBOX_CHECKED};
    }}

    /* ===== 按钮 ===== */
    QPushButton {{
        background-color: {C.SEND_BG};
        color: {C.TEXT_PRIMARY};
        border: 1px solid {C.BUTTON_BORDER};
        border-radius: 6px;
        padding: 6px 16px;
    }}
    QPushButton:hover {{
        border-color: {C.BUTTON_HOVER_BORDER};
        color: {C.BUTTON_HOVER_BORDER};
    }}
    QPushButton:disabled {{
        background-color: {C.SEND_DISABLED_BG};
        color: {C.SEND_DISABLED_ICON};
        border-color: {C.SEND_DISABLED_BG};
    }}

    /* ===== 输入框 ===== */
    QLineEdit, QTextEdit, QPlainTextEdit {{
        background-color: transparent;
        color: {C.TEXT_PRIMARY};
        border: 1px solid {C.BORDER};
        border-radius: 6px;
        padding: 6px 10px;
        selection-background-color: {C.SELECTION_BG};
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
        border-color: {C.TAB_INACTIVE};
    }}

    /* ===== 滚动条 ===== */
    QScrollBar:vertical {{
        background-color: {C.SCROLLBAR_TRACK};
        width: 8px;
        border: none;
    }}
    QScrollBar::handle:vertical {{
        background-color: {C.SCROLLBAR_THUMB};
        min-height: 30px;
        border-radius: 4px;
        margin: 2px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QScrollBar:horizontal {{
        background-color: {C.SCROLLBAR_TRACK};
        height: 8px;
        border: none;
    }}
    QScrollBar::handle:horizontal {{
        background-color: {C.SCROLLBAR_THUMB};
        min-width: 30px;
        border-radius: 4px;
        margin: 2px;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0;
    }}

    /* ===== 状态栏 ===== */
    QStatusBar {{
        background-color: {C.WINDOW_BG};
        color: {C.STATUS_TEXT};
        border-top: 1px solid {C.BORDER};
        font-size: 12px;
    }}
    QStatusBar::item {{
        border: none;
    }}

    /* ===== 分割线 ===== */
    QSplitter::handle {{
        background-color: {C.BORDER};
    }}
    QSplitter::handle:horizontal {{
        width: 2px;
    }}

    /* ===== 标签 ===== */
    QLabel {{
        color: {C.TEXT_PRIMARY};
        background: transparent;
    }}

    /* ===== 工具提示 ===== */
    QToolTip {{
        background-color: {C.PANEL_BG};
        color: {C.TEXT_PRIMARY};
        border: 1px solid {C.BORDER};
        padding: 4px 8px;
    }}
    """
