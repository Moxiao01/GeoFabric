"""
工具栏 — 文件操作 / 地图导航 / 地图工具。

图标来自 resources/icons/ 目录，使用 ui.icons.get_icon() 加载。
"""

from PyQt5.QtWidgets import QToolBar, QAction, QSizePolicy, QWidget
from PyQt5.QtCore import Qt, pyqtSignal

from src.ui.icons import get_icon


class MainToolBar(QToolBar):
    """GeoFabric 主工具栏。"""

    # 文件操作
    new_requested = pyqtSignal()
    open_requested = pyqtSignal()
    save_requested = pyqtSignal()

    # 地图导航
    pan_requested = pyqtSignal()
    zoom_in_requested = pyqtSignal()
    zoom_out_requested = pyqtSignal()
    zoom_full_requested = pyqtSignal()

    # 地图工具
    identify_requested = pyqtSignal()
    measure_requested = pyqtSignal()
    select_requested = pyqtSignal()

    # 图层渲染与专题制图
    single_symbol_requested = pyqtSignal()
    categorized_symbol_requested = pyqtSignal()
    graduated_symbol_requested = pyqtSignal()
    export_map_requested = pyqtSignal()

    # 全局
    settings_requested = pyqtSignal()
    help_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__("Main Toolbar", parent)
        self.setMovable(False)
        self.setToolButtonStyle(Qt.ToolButtonIconOnly)
        self._build_actions()

    def _build_actions(self) -> None:
        # ── 文件操作 ──
        self._add_action("new", "New Session", self.new_requested)
        self._add_action("open", "Open Project", self.open_requested)
        self._add_action("save", "Save Project", self.save_requested)
        self.addSeparator()

        # ── 地图导航 ──
        self._add_action("pan", "Pan", self.pan_requested)
        self._add_action("zoom_in", "Zoom In", self.zoom_in_requested)
        self._add_action("zoom_out", "Zoom Out", self.zoom_out_requested)
        self._add_action("globe", "Zoom to Full Extent", self.zoom_full_requested)
        self.addSeparator()

        # ── 地图工具 ──
        self._add_action("identify", "Identify Features", self.identify_requested)
        self._add_action("measure", "Measure", self.measure_requested)
        self._add_action("select", "Select Features", self.select_requested)
        self.addSeparator()

        # ── 图层渲染与专题制图 ──
        self._add_action("simple", "简单符号渲染", self.single_symbol_requested)
        self._add_action("categorized", "分类渲染", self.categorized_symbol_requested)
        self._add_action("graduated", "渐进渲染", self.graduated_symbol_requested)
        self._add_action("export", "导出专题图", self.export_map_requested)
        self.addSeparator()

        # ── 全局 ──
        self._add_action("settings", "Settings", self.settings_requested)
        self._add_action("help", "Help", self.help_requested)

    def _add_action(self, icon_name: str, tooltip: str, signal) -> QAction:
        action = QAction(get_icon(icon_name), "", self)
        action.setToolTip(tooltip)
        action.triggered.connect(signal.emit)
        self.addAction(action)
        return action
