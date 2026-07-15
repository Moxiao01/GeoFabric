"""
属性表查看对话框。

双击图层弹出，显示矢量图层的属性数据。
使用 QTableView + 自定义 Model 实现高性能显示。
"""

from __future__ import annotations

from typing import Any

import geopandas as gpd
from PyQt5.QtCore import QAbstractTableModel, QModelIndex, QSortFilterProxyModel, Qt
from PyQt5.QtWidgets import (
    QDialog,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from src.core.config import ThemeColors as C

_INVALID_INDEX = QModelIndex()

# 兼容旧项目：新项目使用 QGIS QgsProject，没有 geofabric_gis
try:
    from geofabric_gis.layer_store import LayerStore
except ImportError:
    LayerStore = None


class PandasModel(QAbstractTableModel):
    """GeoDataFrame → QAbstractTableModel 适配器。"""

    def __init__(self, gdf: gpd.GeoDataFrame, parent=None):
        super().__init__(parent)
        self._gdf = gdf
        self._columns = [c for c in gdf.columns if c != "geometry"]

    def rowCount(self, parent=_INVALID_INDEX) -> int:  # noqa: N802
        return len(self._gdf)

    def columnCount(self, parent=_INVALID_INDEX) -> int:  # noqa: N802
        return len(self._columns)

    def data(self, index: QModelIndex, role=Qt.DisplayRole) -> Any:
        if not index.isValid() or role not in (Qt.DisplayRole, Qt.ToolTipRole):
            return None
        col = self._columns[index.column()]
        val = self._gdf.iloc[index.row()][col]
        if val is None:
            return ""
        return str(val)

    def headerData(  # noqa: N802
        self, section: int, orientation, role=Qt.DisplayRole
    ):
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            return self._columns[section]
        return str(section + 1)

    def sort(self, column: int, order=Qt.AscendingOrder) -> None:
        col = self._columns[column]
        self.beginResetModel()
        self._gdf = self._gdf.sort_values(col, ascending=(order == Qt.AscendingOrder)).reset_index(
            drop=True
        )
        self.endResetModel()


class AttributeTableDialog(QDialog):
    """属性表查看对话框。"""

    def __init__(self, layer_name: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"属性表 — {layer_name}")
        self.setMinimumSize(700, 500)
        self._setup_ui(layer_name)

    def _setup_ui(self, layer_name: str) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        store = LayerStore.instance()
        data = store.get_layer(layer_name)

        if data is None or not isinstance(data, gpd.GeoDataFrame):
            layout.addWidget(QLabel(f"图层 '{layer_name}' 不是矢量图层或不存在"))
            return

        fields = [c for c in data.columns if c != "geometry"]
        info_label = QLabel(f"共 {len(data)} 条要素，{len(fields)} 个字段")
        info_label.setStyleSheet(f"color: {C.TEXT_SECONDARY}; font-size: 12px;")
        layout.addWidget(info_label)

        search = QLineEdit()
        search.setPlaceholderText("搜索过滤...")
        search.setClearButtonEnabled(True)
        search.setStyleSheet(
            f"QLineEdit {{ background: #252530; color: {C.TEXT_PRIMARY}; "
            f"border: 1px solid {C.BORDER}; border-radius: 4px; padding: 4px 8px; }}"
        )
        layout.addWidget(search)

        self._model = PandasModel(data)
        self._proxy = QSortFilterProxyModel()
        self._proxy.setSourceModel(self._model)
        self._proxy.setFilterCaseSensitivity(Qt.CaseInsensitive)
        search.textChanged.connect(self._proxy.setFilterFixedString)

        table = QTableView()
        table.setModel(self._proxy)
        table.setSortingEnabled(True)
        table.setAlternatingRowColors(True)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        table.horizontalHeader().setStretchLastSection(True)
        table.verticalHeader().setDefaultSectionSize(28)
        table.setStyleSheet(
            f"QTableView {{ background: #1e1e28; color: {C.TEXT_PRIMARY}; "
            f"gridline-color: {C.BORDER}; alternate-background-color: #252530; }}"
            f"QHeaderView::section {{ background: #2a2a38; color: {C.TEXT_PRIMARY}; "
            f"border: 1px solid {C.BORDER}; padding: 4px; }}"
        )
        layout.addWidget(table)

        self.setStyleSheet(f"QDialog {{ background-color: {C.PANEL_BG}; }}")
