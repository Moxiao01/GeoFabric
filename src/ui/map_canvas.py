"""
中间区域 — Map Canvas。
"""

from __future__ import annotations

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QColor

from src.core.config import ThemeColors as C


class MapCanvas(QWidget):
    """地图画布面板。"""

    coordinates_changed = pyqtSignal(float, float)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._canvas = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        try:
            from qgis.gui import QgsMapCanvas
            from qgis.core import QgsRectangle, QgsCoordinateReferenceSystem

            self._canvas = QgsMapCanvas()
            self._canvas.setCanvasColor(QColor(C.CANVAS_BG))
            self._canvas.setDestinationCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
            self._canvas.setExtent(QgsRectangle(-180, -90, 180, 90))
            self._canvas.enableAntiAliasing(True)
            self._canvas.xyCoordinates.connect(
                lambda p: self.coordinates_changed.emit(p.x(), p.y())
            )
            layout.addWidget(self._canvas)
        except ImportError:
            placeholder = QLabel("Map Canvas\n(QGIS not available)")
            placeholder.setAlignment(Qt.AlignCenter)
            placeholder.setStyleSheet(
                f"QLabel {{ background-color: {C.CANVAS_BG}; "
                f"color: {C.TEXT_SECONDARY}; font-size: 16px; }}"
            )
            layout.addWidget(placeholder)

    def refresh(self) -> None:
        if self._canvas:
            self._canvas.refresh()

    def zoom_full_extent(self) -> None:
        if self._canvas:
            self._canvas.zoomToFullExtent()

    def zoom_to_layer(self, layer) -> None:
        if self._canvas and layer:
            self._canvas.setExtent(layer.extent())
            self._canvas.refresh()

    def add_layer(self, layer) -> None:
        if self._canvas:
            from qgis.core import QgsProject
            QgsProject.instance().addMapLayer(layer)
            self._canvas.setLayers(list(QgsProject.instance().mapLayers().values()))
            self._canvas.zoomToFullExtent()
            self._canvas.refresh()

    @property
    def canvas(self):
        return self._canvas
