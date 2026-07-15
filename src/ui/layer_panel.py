"""
左侧面板 — Layer Manager。
"""

from __future__ import annotations

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem,
    QPushButton, QMenu,
)
from PyQt5.QtCore import Qt, QPoint, pyqtSignal

from src.core.config import ThemeColors as C
from src.ui.icons import get_icon


class LayerItem(QTreeWidgetItem):
    """图层树节点。"""

    def __init__(
        self,
        name: str,
        geometry_type: str = "polygon",
        visible: bool = True,
        layer_id: str | None = None,
    ):
        super().__init__()
        self._layer_name = name
        self._layer_id = layer_id or name
        self._geometry_type = geometry_type
        self.setCheckState(0, Qt.Checked if visible else Qt.Unchecked)
        icon_map = {
            "line": "layer_line", "polygon": "layer_polygon",
            "point": "layer_point", "raster": "layer_raster",
        }
        self.setIcon(1, get_icon(icon_map.get(geometry_type, "layer_polygon")))
        self.setText(2, name)

    @property
    def layer_name(self) -> str:
        return self._layer_name

    @property
    def layer_id(self) -> str:
        return self._layer_id

    @property
    def is_visible(self) -> bool:
        return self.checkState(0) == Qt.Checked


class LayerPanel(QWidget):
    """Layer Manager 面板。"""

    visibility_changed = pyqtSignal(str, bool)
    layer_selected = pyqtSignal(str)
    layer_remove_requested = pyqtSignal(str)
    layer_removed = pyqtSignal(str)
    render_mode_change_requested = pyqtSignal(str, str)
    layer_double_clicked = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        toolbar = QWidget()
        tb_layout = QHBoxLayout(toolbar)
        tb_layout.setContentsMargins(8, 4, 8, 4)

        btn_style = (
            f"QPushButton {{ background: transparent; color: {C.TEXT_SECONDARY}; "
            f"border: none; font-size: 14px; padding: 2px 6px; }}"
            f"QPushButton:hover {{ color: {C.TEXT_PRIMARY}; }}"
        )

        btn_all = QPushButton("☑")
        btn_all.setToolTip("全选/取消全选")
        btn_all.setStyleSheet(btn_style)
        btn_all.clicked.connect(self._toggle_all)
        tb_layout.addWidget(btn_all)
        tb_layout.addStretch()
        layout.addWidget(toolbar)

        self._tree = QTreeWidget()
        self._tree.setHeaderHidden(True)
        self._tree.setColumnCount(3)
        self._tree.setColumnWidth(0, 24)
        self._tree.setColumnWidth(1, 24)
        self._tree.setRootIsDecorated(False)
        self._tree.itemChanged.connect(self._on_item_changed)
        self._tree.itemClicked.connect(self._on_item_clicked)
        self._tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        self._tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self._tree.customContextMenuRequested.connect(self._show_context_menu)
        layout.addWidget(self._tree)

    def add_layer(
        self,
        name: str,
        geometry_type: str = "polygon",
        visible: bool = True,
        layer_id: str | None = None,
    ) -> None:
        self._tree.addTopLevelItem(LayerItem(name, geometry_type, visible, layer_id))

    def remove_layer(self, layer_id: str) -> None:
        for i in range(self._tree.topLevelItemCount()):
            item = self._tree.topLevelItem(i)
            if isinstance(item, LayerItem) and item.layer_id == layer_id:
                self._tree.takeTopLevelItem(i)
                self.layer_removed.emit(layer_id)
                return

    def clear_layers(self) -> None:
        self._tree.clear()

    def current_layer_id(self) -> str | None:
        item = self._tree.currentItem()
        if isinstance(item, LayerItem):
            return item.layer_id
        return None

    def _toggle_all(self) -> None:
        any_unchecked = any(
            not self._tree.topLevelItem(i).is_visible
            for i in range(self._tree.topLevelItemCount())
            if isinstance(self._tree.topLevelItem(i), LayerItem)
        )
        state = Qt.Checked if any_unchecked else Qt.Unchecked
        for i in range(self._tree.topLevelItemCount()):
            item = self._tree.topLevelItem(i)
            if isinstance(item, LayerItem):
                item.setCheckState(0, state)

    def _on_item_changed(self, item, column):
        if column == 0 and isinstance(item, LayerItem):
            self.visibility_changed.emit(item.layer_id, item.is_visible)

    def _on_item_clicked(self, item, column):
        if isinstance(item, LayerItem):
            self.layer_selected.emit(item.layer_id)

    def _show_context_menu(self, position: QPoint) -> None:
        item = self._tree.itemAt(position)
        if not isinstance(item, LayerItem):
            return

        menu = QMenu(self)
        remove_action = menu.addAction("移除图层")
        render_menu = menu.addMenu("更改渲染模式")
        single_symbol_action = render_menu.addAction("单一符号")
        categorized_action = render_menu.addAction("分类渲染")
        graduated_action = render_menu.addAction("分级渲染")

        action = menu.exec_(self._tree.viewport().mapToGlobal(position))
        if action == remove_action:
            self.layer_remove_requested.emit(item.layer_id)
        elif action == single_symbol_action:
            self.render_mode_change_requested.emit(item.layer_id, "single")
        elif action == categorized_action:
            self.render_mode_change_requested.emit(item.layer_id, "categorized")
        elif action == graduated_action:
            self.render_mode_change_requested.emit(item.layer_id, "graduated")

    def _on_item_double_clicked(self, item, column):
        if isinstance(item, LayerItem):
            self.layer_double_clicked.emit(item.layer_id)
