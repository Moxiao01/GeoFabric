from __future__ import annotations

import json
import sys
from types import ModuleType, SimpleNamespace

from src.agent.tools import qgis_tools


def test_run_algorithm_returns_structured_json(monkeypatch, tmp_path) -> None:
    output = tmp_path / "result.gpkg"

    class Registry:
        @staticmethod
        def algorithmById(algorithm_id: str):  # noqa: N802
            return object() if algorithm_id == "native:buffer" else None

    class QgsApplication:
        @staticmethod
        def instance():
            return object()

        @staticmethod
        def processingRegistry():  # noqa: N802
            return Registry()

    qgis_module = ModuleType("qgis")
    core_module = ModuleType("qgis.core")
    core_module.QgsApplication = QgsApplication
    processing_module = ModuleType("processing")
    processing_module.run = lambda algorithm_id, params: {"OUTPUT": params["OUTPUT"]}
    monkeypatch.setitem(sys.modules, "qgis", qgis_module)
    monkeypatch.setitem(sys.modules, "qgis.core", core_module)
    monkeypatch.setitem(sys.modules, "processing", processing_module)
    monkeypatch.setattr(qgis_tools, "sanitize_output_path", lambda path: path)

    payload = json.loads(qgis_tools._run_algorithm("native:buffer", {"OUTPUT": str(output)}))
    assert payload == {
        "success": True,
        "algorithm": "native:buffer",
        "outputs": {"OUTPUT": str(output)},
    }


def test_spatial_predicate_enum_mappings(monkeypatch) -> None:
    captured: list[tuple[str, dict[str, object]]] = []
    monkeypatch.setattr(qgis_tools, "_load_vector", lambda path: path)
    monkeypatch.setattr(
        qgis_tools,
        "_run_algorithm",
        lambda algorithm, params: captured.append((algorithm, params)) or "ok",
    )

    qgis_tools._select_by_loc("a", "within", "b", "out")
    assert captured[-1][1]["PREDICATE"] == [6]
    qgis_tools._join_by_loc("a", "b", "within", "out")
    assert captured[-1][1]["PREDICATE"] == [5]


def test_zonal_statistics_enum_mapping(monkeypatch) -> None:
    captured: dict[str, object] = {}
    monkeypatch.setattr(qgis_tools, "_load_vector", lambda path: path)
    monkeypatch.setattr(qgis_tools, "_load_raster", lambda path: path)
    monkeypatch.setattr(
        qgis_tools,
        "_run_algorithm",
        lambda algorithm, params: captured.update(params) or "ok",
    )

    qgis_tools._zonal_stats("zones", "raster", "mean", "out")
    assert captured["STATISTICS"] == [2]
    qgis_tools._zonal_stats("zones", "raster", "max", "out")
    assert captured["STATISTICS"] == [6]


def test_nearest_hub_uses_requested_or_first_field(monkeypatch) -> None:
    fields = [SimpleNamespace(name=lambda: "hub_id")]
    layer = SimpleNamespace(fields=lambda: fields)
    captured: dict[str, object] = {}
    monkeypatch.setattr(qgis_tools, "_load_vector", lambda path: layer)
    monkeypatch.setattr(
        qgis_tools,
        "_run_algorithm",
        lambda algorithm, params: captured.update(params) or "ok",
    )

    qgis_tools._near("input", "hubs", "out")
    assert captured["FIELD"] == "hub_id"
    qgis_tools._near("input", "hubs", "out", hub_field="name")
    assert captured["FIELD"] == "name"
