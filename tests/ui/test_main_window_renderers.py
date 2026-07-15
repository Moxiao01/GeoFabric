from __future__ import annotations

import sys
from types import ModuleType

import pytest

from src.ui.main_window import MainWindow


class FakeField:
    def __init__(self, name: str, is_numeric: bool = False):
        self._name = name
        self._is_numeric = is_numeric

    def name(self) -> str:
        return self._name

    def isNumeric(self) -> bool:
        return self._is_numeric


class FakeLayer:
    def __init__(self, fields: list[FakeField], features: list[dict[str, object]]):
        self._fields = fields
        self._features = features
        self.renderer = None
        self.repaint_count = 0

    def fields(self) -> list[FakeField]:
        return self._fields

    def getFeatures(self) -> list[dict[str, object]]:
        return self._features

    def geometryType(self) -> int:
        return 2

    def setRenderer(self, renderer) -> None:
        self.renderer = renderer

    def triggerRepaint(self) -> None:
        self.repaint_count += 1


class FakeCanvas:
    def __init__(self):
        self.refresh_count = 0

    def refresh(self) -> None:
        self.refresh_count += 1


class FakeSymbol:
    @staticmethod
    def defaultSymbol(geometry_type: int):
        return FakeSymbol()


class FakeRendererCategory:
    def __init__(self, value: object, symbol: FakeSymbol, label: str):
        self.value = value
        self.symbol = symbol
        self.label = label


class FakeRendererRange:
    def __init__(self, lower: float, upper: float, symbol: FakeSymbol, label: str):
        self.lower = lower
        self.upper = upper
        self.symbol = symbol
        self.label = label


class FakeCategorizedSymbolRenderer:
    def __init__(self, field_name: str, categories: list[object]):
        self.field_name = field_name
        self.categories = categories


class FakeGraduatedSymbolRenderer:
    def __init__(self, field_name: str, ranges: list[object]):
        self.field_name = field_name
        self.ranges = ranges


@pytest.fixture
def fake_qgis_core(monkeypatch):
    fake_qgis = ModuleType("qgis")
    fake_core = ModuleType("qgis.core")
    fake_core.QgsCategorizedSymbolRenderer = FakeCategorizedSymbolRenderer
    fake_core.QgsGraduatedSymbolRenderer = FakeGraduatedSymbolRenderer
    fake_core.QgsRendererCategory = FakeRendererCategory
    fake_core.QgsRendererRange = FakeRendererRange
    fake_core.QgsSymbol = FakeSymbol
    monkeypatch.setitem(sys.modules, "qgis", fake_qgis)
    monkeypatch.setitem(sys.modules, "qgis.core", fake_core)
    return fake_core


@pytest.fixture
def render_window():
    window = MainWindow.__new__(MainWindow)
    window._map_canvas = FakeCanvas()
    window._current_vector_layer = lambda: None
    window._choose_render_field = lambda title, label, field_names: field_names[0]
    return window


def test_categorized_renderer_applies_core_renderer(
    fake_qgis_core, render_window
) -> None:
    layer = FakeLayer(
        [FakeField("district")],
        [{"district": "A"}, {"district": "B"}, {"district": "A"}],
    )

    render_window.Categorized_Symbol_Renderer(layer)

    assert isinstance(layer.renderer, FakeCategorizedSymbolRenderer)
    assert layer.renderer.field_name == "district"
    assert [category.value for category in layer.renderer.categories] == ["A", "B"]
    assert layer.repaint_count == 1
    assert render_window._map_canvas.refresh_count == 1


def test_graduated_renderer_uses_selected_numeric_field(
    fake_qgis_core, render_window
) -> None:
    layer = FakeLayer(
        [FakeField("density", is_numeric=True), FakeField("area", is_numeric=True)],
        [
            {"density": 100.0, "area": 10.0},
            {"density": 200.0, "area": 30.0},
        ],
    )
    render_window._choose_render_field = lambda title, label, field_names: "area"

    render_window.Graduated_Symbol_Renderer(layer)

    assert isinstance(layer.renderer, FakeGraduatedSymbolRenderer)
    assert layer.renderer.field_name == "area"
    assert len(layer.renderer.ranges) == 1
    assert layer.renderer.ranges[0].lower == 10.0
    assert layer.renderer.ranges[0].upper == 30.0
    assert layer.repaint_count == 1
    assert render_window._map_canvas.refresh_count == 1


def test_categorized_renderer_skips_when_field_dialog_cancelled(
    fake_qgis_core, render_window
) -> None:
    layer = FakeLayer([FakeField("district")], [{"district": "A"}])
    render_window._choose_render_field = lambda title, label, field_names: None

    render_window.Categorized_Symbol_Renderer(layer)

    assert layer.renderer is None
    assert layer.repaint_count == 0
    assert render_window._map_canvas.refresh_count == 0


def test_graduated_renderer_warns_without_numeric_fields(
    fake_qgis_core,
    monkeypatch,
    render_window,
) -> None:
    warnings: list[tuple[str, str]] = []
    monkeypatch.setattr(
        "src.ui.main_window.QMessageBox.warning",
        lambda parent, title, message: warnings.append((title, message)),
    )
    layer = FakeLayer([FakeField("name")], [{"name": "A"}])

    render_window.Graduated_Symbol_Renderer(layer)

    assert layer.renderer is None
    assert warnings == [("分级渲染", "当前图层没有可用于分级渲染的数值字段。")]
    assert render_window._map_canvas.refresh_count == 0
