"""
工具箱自定义绘制代理。

ArcMap 风格的工具项渲染：图标 + 名称 + 描述。
"""

from __future__ import annotations

from PyQt5.QtCore import QModelIndex, QRectF, QSize, Qt
from PyQt5.QtGui import QColor, QFont, QPainter
from PyQt5.QtWidgets import QStyle, QStyledItemDelegate, QStyleOptionViewItem

from src.core.config import ThemeColors as C
from src.ui.toolbox_model import ROLE_DESCRIPTION, ROLE_IS_CATEGORY


class ToolboxItemDelegate(QStyledItemDelegate):
    """ArcMap 风格工具项绘制代理。"""

    TOOL_HEIGHT = 48
    CATEGORY_HEIGHT = 32
    ICON_SIZE = 20
    LEFT_PADDING = 8
    ICON_TEXT_GAP = 8

    def paint(
        self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex
    ) -> None:
        painter.save()
        is_category = index.data(ROLE_IS_CATEGORY)

        # 背景
        if option.state & QStyle.State_Selected:
            painter.fillRect(option.rect, QColor(C.SELECTION_BG))
        elif option.state & QStyle.State_MouseOver:
            painter.fillRect(option.rect, QColor(C.HOVER_BG))

        if is_category:
            self._paint_category(painter, option, index)
        else:
            self._paint_tool(painter, option, index)

        painter.restore()

    def _paint_category(
        self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex
    ) -> None:
        r = option.rect

        # 左侧金色竖线
        painter.fillRect(r.left(), r.top(), 3, r.height(), QColor(C.TITLE_TEXT))

        # 图标
        icon = index.data(Qt.DecorationRole)
        if icon:
            icon_rect = QRectF(
                r.left() + self.LEFT_PADDING + 3,
                r.top() + (r.height() - self.ICON_SIZE) / 2,
                self.ICON_SIZE,
                self.ICON_SIZE,
            )
            icon.paint(painter, icon_rect.toRect())

        # 分类名称
        x_offset = r.left() + self.LEFT_PADDING + 3 + self.ICON_SIZE + self.ICON_TEXT_GAP
        font = QFont("Microsoft YaHei", 12)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor(C.TITLE_TEXT))
        text_rect = QRectF(x_offset, r.top(), r.width() - x_offset - 10, r.height())
        painter.drawText(
            text_rect, Qt.AlignVCenter | Qt.AlignLeft,
            index.data(Qt.DisplayRole) or "",
        )

    def _paint_tool(
        self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex
    ) -> None:
        r = option.rect

        # 图标
        icon = index.data(Qt.DecorationRole)
        if icon:
            icon_rect = QRectF(
                r.left() + self.LEFT_PADDING + 8,
                r.top() + (r.height() - self.ICON_SIZE) / 2,
                self.ICON_SIZE,
                self.ICON_SIZE,
            )
            icon.paint(painter, icon_rect.toRect())

        x_offset = r.left() + self.LEFT_PADDING + 8 + self.ICON_SIZE + self.ICON_TEXT_GAP
        text_width = r.width() - x_offset - 10

        # 工具名称（粗体）
        name_font = QFont("Microsoft YaHei", 11)
        name_font.setBold(True)
        painter.setFont(name_font)
        painter.setPen(QColor(C.TEXT_PRIMARY))
        name_rect = QRectF(x_offset, r.top() + 4, text_width, 18)
        painter.drawText(
            name_rect, Qt.AlignVCenter | Qt.AlignLeft,
            index.data(Qt.DisplayRole) or "",
        )

        # 描述（小字灰色）
        desc = index.data(ROLE_DESCRIPTION) or ""
        if desc:
            desc_font = QFont("Microsoft YaHei", 9)
            painter.setFont(desc_font)
            painter.setPen(QColor(C.TEXT_SECONDARY))
            desc_rect = QRectF(x_offset, r.top() + 22, text_width, 18)
            painter.drawText(desc_rect, Qt.AlignVCenter | Qt.AlignLeft, desc)

    def sizeHint(
        self, option: QStyleOptionViewItem, index: QModelIndex
    ) -> QSize:
        is_category = index.data(ROLE_IS_CATEGORY)
        if is_category:
            return QSize(200, self.CATEGORY_HEIGHT)
        return QSize(200, self.TOOL_HEIGHT)
