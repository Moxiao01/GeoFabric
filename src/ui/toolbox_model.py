"""
工具箱数据模型。

提供 ToolboxModel（StandardItemModel）和 ToolboxFilterProxy（搜索过滤代理）。
"""

from __future__ import annotations

import math

from PyQt5.QtCore import QSortFilterProxyModel, QModelIndex, QPointF, Qt
from PyQt5.QtGui import (
    QBrush,
    QColor,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)
from PyQt5.QtGui import QStandardItem, QStandardItemModel


# ── 自定义数据角色 ──

ROLE_ALGO_ID = Qt.UserRole + 1
ROLE_DESCRIPTION = Qt.UserRole + 2
ROLE_IS_CATEGORY = Qt.UserRole + 3

# 分类颜色映射（用于图标绘制）
_CATEGORY_COLORS: dict[str, str] = {
    "矢量分析": "#60A5FA",
    "栅格分析": "#FBBF24",
    "地形分析": "#34D399",
    "空间统计": "#F472B6",
    "密度分析": "#FB923C",
    "插值分析": "#A78BFA",
    "水文分析": "#38BDF8",
    "数据预处理": "#9CA3AF",
    "网络分析": "#F87171",
}

# 分类符号标识
_CATEGORY_SYMBOLS: dict[str, str] = {
    "矢量分析": "polygon",
    "栅格分析": "grid",
    "地形分析": "mountain",
    "空间统计": "chart",
    "密度分析": "heat",
    "插值分析": "interp",
    "水文分析": "drop",
    "数据预处理": "gear",
    "网络分析": "network",
}


def get_category_icon(category_key: str) -> QIcon:
    """为分类生成 20x20 的程序化图标。"""
    pixmap = QPixmap(20, 20)
    pixmap.fill(Qt.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.Antialiasing, True)

    color = QColor(_CATEGORY_COLORS.get(category_key, "#60A5FA"))
    symbol = _CATEGORY_SYMBOLS.get(category_key, "polygon")

    # 背景圆
    p.setBrush(QBrush(color))
    p.setPen(Qt.NoPen)
    p.drawEllipse(1, 1, 18, 18)

    # 白色符号
    p.setPen(QPen(QColor("white"), 1.5))
    p.setBrush(Qt.NoBrush)

    if symbol == "polygon":
        pts = QPolygonF([QPointF(10, 4), QPointF(16, 16), QPointF(4, 16)])
        p.drawPolygon(pts)
    elif symbol == "grid":
        for yy in (6, 10, 14):
            p.drawLine(6, yy, 14, yy)
        for xx in (6, 10, 14):
            p.drawLine(xx, 6, xx, 14)
    elif symbol == "mountain":
        p.drawPolyline(QPolygonF([QPointF(4, 16), QPointF(10, 5), QPointF(16, 16)]))
    elif symbol == "chart":
        p.drawLine(5, 16, 15, 16)
        p.drawRect(6, 10, 2, 6)
        p.drawRect(9, 6, 2, 10)
        p.drawRect(12, 8, 2, 8)
    elif symbol == "heat":
        p.drawEllipse(7, 7, 6, 6)
        p.drawEllipse(5, 5, 10, 10)
    elif symbol == "interp":
        path = QPainterPath()
        path.moveTo(4, 14)
        path.cubicTo(8, 4, 12, 16, 16, 6)
        p.drawPath(path)
    elif symbol == "drop":
        path = QPainterPath()
        path.moveTo(10, 4)
        path.cubicTo(6, 10, 5, 14, 10, 16)
        path.cubicTo(15, 14, 14, 10, 10, 4)
        p.fillPath(path, QBrush(QColor("white")))
    elif symbol == "gear":
        pts = []
        for i in range(8):
            angle = i * math.pi / 4
            r = 7 if i % 2 == 0 else 5
            pts.append(QPointF(10 + r * math.cos(angle), 10 + r * math.sin(angle)))
        p.drawPolygon(QPolygonF(pts))
    elif symbol == "network":
        p.drawEllipse(5, 5, 4, 4)
        p.drawEllipse(11, 5, 4, 4)
        p.drawEllipse(8, 11, 4, 4)
        p.drawLine(7, 7, 13, 7)
        p.drawLine(7, 7, 10, 13)
        p.drawLine(13, 7, 10, 13)

    p.end()
    return QIcon(pixmap)


class ToolboxModel(QStandardItemModel):
    """工具箱数据模型。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._load_categories()

    def _load_categories(self) -> None:
        from ui.toolbox_panel import TOOL_CATEGORIES

        for category_key, cat_info in TOOL_CATEGORIES.items():
            cat_item = QStandardItem(cat_info["name"])
            cat_item.setEditable(False)
            cat_item.setSelectable(False)
            cat_item.setData(True, ROLE_IS_CATEGORY)
            cat_item.setData(category_key, Qt.UserRole)
            cat_item.setIcon(get_category_icon(category_key))

            for algo_id, algo_name, algo_desc in cat_info["tools"]:
                tool_item = QStandardItem(algo_name)
                tool_item.setEditable(False)
                tool_item.setSelectable(True)
                tool_item.setData(False, ROLE_IS_CATEGORY)
                tool_item.setData(algo_id, ROLE_ALGO_ID)
                tool_item.setData(algo_desc, ROLE_DESCRIPTION)
                tool_item.setToolTip(algo_desc)
                cat_item.appendRow(tool_item)

            self.appendRow(cat_item)


class ToolboxFilterProxy(QSortFilterProxyModel):
    """搜索过滤代理，支持分类保留。"""

    def filterAcceptsRow(self, source_row: int, source_parent: QModelIndex) -> bool:
        model = self.sourceModel()
        index = model.index(source_row, 0, source_parent)

        is_category = model.data(index, ROLE_IS_CATEGORY)
        if is_category:
            for i in range(model.rowCount(index)):
                child = model.index(i, 0, index)
                if self._matches_filter(child):
                    return True
            return False

        return self._matches_filter(index)

    def _matches_filter(self, index: QModelIndex) -> bool:
        model = self.sourceModel()
        text = model.data(index, Qt.DisplayRole) or ""
        desc = model.data(index, ROLE_DESCRIPTION) or ""
        pattern = self.filterRegularExpression().pattern().lower()
        return pattern in text.lower() or pattern in desc.lower()
