from __future__ import annotations

import sys
from types import ModuleType

from src.agent.tools.discovery import _build_algorithm_tool


def _install_qgis(monkeypatch, algorithm) -> None:
    class Registry:
        @staticmethod
        def algorithmById(algorithm_id: str):  # noqa: N802
            return algorithm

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
    monkeypatch.setitem(sys.modules, "qgis", qgis_module)
    monkeypatch.setitem(sys.modules, "qgis.core", core_module)


def test_discovery_hides_unregistered_algorithm(monkeypatch) -> None:
    _install_qgis(monkeypatch, None)
    assert _build_algorithm_tool("missing:algorithm") is None


def test_discovery_builds_registered_algorithm(monkeypatch) -> None:
    class Algorithm:
        @staticmethod
        def displayName() -> str:  # noqa: N802
            return "Buffer by M"

    _install_qgis(monkeypatch, Algorithm())
    tool = _build_algorithm_tool("native:bufferbym")
    assert tool is not None
    assert tool.name == "qgis_native_bufferbym"
