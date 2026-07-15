"""
图标加载工具。

从 resources/icons/ 目录加载图标文件，支持 ico 和 bmp 格式。
当图标文件不存在时，自动回退到 QStyle 内置标准图标。
"""

from __future__ import annotations

from PyQt5.QtCore import QSize
from PyQt5.QtGui import QIcon, QPixmap
from PyQt5.QtWidgets import QApplication, QStyle

from src.core.config import ICONS_DIR

_DEFAULT_ICON_SIZE = QSize(16, 16)

# 图标文件映射（功能名 → 相对路径）
_ICON_MAP: dict[str, str] = {
    "app": "geofabric.svg",
    "new": "国内某知名GIS软件的图标/新建.ico",
    "open": "国内某知名GIS软件的图标/打开.ico",
    "save": "国内某知名GIS软件的图标/保存.ico",
    "print": "国内某知名GIS软件的图标/打印.ico",
    "undo": "国内某知名GIS软件的图标/撤消.ico",
    "redo": "国内某知名GIS软件的图标/重新执行.ico",
    "copy": "国内某知名GIS软件的图标/复制.ico",
    "cut": "国内某知名GIS软件的图标/剪切.ico",
    "paste": "国内某知名GIS软件的图标/粘贴.ico",
    "zoom_in": "MapX/ZoomIn.bmp",
    "zoom_out": "MapX/ZoomOut.bmp",
    "pan": "MapX/Pan.bmp",
    "globe": "MapX/Globe1.bmp",
    "identify": "国内某知名GIS软件的图标/鼠标查询高程.ico",
    "measure": "国内某知名GIS软件的图标/剖面图.ico",
    "select": "ToolIco/05.ico",
    "simple": "国内某知名GIS软件的图标/绘制地图.ico",
    "categorized": "Bmps/Maps.bmp",
    "graduated": "Bmps/MapProperties.bmp",
    "export": "国内某知名GIS软件的图标/打印.ico",
    "contour": "国内某知名GIS软件的图标/提取等值线.ico",
    "viewshed": "国内某知名GIS软件的图标/可视范围.ico",
    "workspace": "国内某知名GIS软件的图标/工作空间.ico",
    "draw_map": "国内某知名GIS软件的图标/绘制地图.ico",
    "draw_scale": "国内某知名GIS软件的图标/绘制比例尺.ico",
    "draw_north": "国内某知名GIS软件的图标/绘制方向标.ico",
    "snap": "国内某知名GIS软件的图标/捕捉设置.ico",
    "help": "国内某知名GIS软件的图标/帮助.ico",
    "about": "国内某知名GIS软件的图标/关于.ico",
    "settings": "Bmps/COG.BMP",
    "delete": "MapX/DELETE.BMP",
    "close": "Bmps/Close.bmp",
    "filter": "Bmps/Filter.bmp",
    "search": "Bmps/SEARCHFM.BMP",
    "maps": "Bmps/Maps.bmp",
    "map_properties": "Bmps/MapProperties.bmp",
    "layer_line": "ToolIco/n01.ico",
    "layer_polygon": "ToolIco/n02.ico",
    "layer_point": "ToolIco/n03.ico",
    "layer_raster": "ToolIco/n04.ico",
}

# QStyle 标准图标回退映射（功能名 → QStyle 标准像素图）
_STYLE_FALLBACK: dict[str, QStyle.StandardPixmap] = {
    "new": QStyle.SP_FileIcon,
    "open": QStyle.SP_DialogOpenButton,
    "save": QStyle.SP_DialogSaveButton,
    "print": QStyle.SP_DialogApplyButton,
    "undo": QStyle.SP_ArrowBack,
    "redo": QStyle.SP_ArrowForward,
    "copy": QStyle.SP_FileDialogDetailedView,
    "cut": QStyle.SP_TrashIcon,
    "paste": QStyle.SP_FileDialogListView,
    "zoom_in": QStyle.SP_TitleBarMaxButton,
    "zoom_out": QStyle.SP_TitleBarMinButton,
    "pan": QStyle.SP_ArrowRight,
    "globe": QStyle.SP_DriveNetIcon,
    "identify": QStyle.SP_FileDialogInfoView,
    "measure": QStyle.SP_FileDialogEnd,
    "select": QStyle.SP_DialogYesButton,
    "simple": QStyle.SP_FileDialogDetailedView,
    "categorized": QStyle.SP_FileDialogListView,
    "graduated": QStyle.SP_FileDialogContentsView,
    "export": QStyle.SP_DialogSaveButton,
    "help": QStyle.SP_DialogHelpButton,
    "about": QStyle.SP_DialogHelpButton,
    "settings": QStyle.SP_FileDialogListView,
    "delete": QStyle.SP_TrashIcon,
    "close": QStyle.SP_TitleBarCloseButton,
    "filter": QStyle.SP_FileDialogContentsView,
    "search": QStyle.SP_FileDialogContentsView,
}


def get_icon(name: str) -> QIcon:
    """按功能名获取图标。优先加载文件，不存在时回退到 QStyle 标准图标。"""
    # 尝试从文件加载
    rel_path = _ICON_MAP.get(name)
    if rel_path:
        full_path = ICONS_DIR / rel_path
        if full_path.exists():
            return QIcon(str(full_path))

    # 回退到 QStyle 标准图标
    style_key = _STYLE_FALLBACK.get(name)
    if style_key is not None:
        app = QApplication.instance()
        if app is not None:
            style = app.style()
            if style is not None:
                return style.standardIcon(style_key)

    return QIcon()


def get_icon_pixmap(name: str, size: QSize = _DEFAULT_ICON_SIZE) -> QPixmap:
    """获取图标的 Pixmap。"""
    icon = get_icon(name)
    return icon.pixmap(size)


def icon_exists(name: str) -> bool:
    """检查图标是否存在（文件或 QStyle 回退）。"""
    rel_path = _ICON_MAP.get(name)
    if rel_path and (ICONS_DIR / rel_path).exists():
        return True
    return name in _STYLE_FALLBACK
