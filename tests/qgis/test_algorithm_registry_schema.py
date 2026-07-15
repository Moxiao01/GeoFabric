from __future__ import annotations

from src.qgis.algorithms import ALGORITHMS


def _parameter_names(algorithm_id: str) -> list[str]:
    return [param["name"] for param in ALGORITHMS[algorithm_id]["params"]]


def test_qgis_344_raster_parameter_names() -> None:
    assert _parameter_names("native:hillshade") == [
        "INPUT",
        "Z_FACTOR",
        "AZIMUTH",
        "V_ANGLE",
    ]
    assert _parameter_names("native:reclassifybytable")[:3] == [
        "INPUT_RASTER",
        "RASTER_BAND",
        "TABLE",
    ]
    assert _parameter_names("native:zonalstatisticsfb")[:3] == [
        "INPUT",
        "INPUT_RASTER",
        "RASTER_BAND",
    ]


def test_qgis_344_vector_and_statistics_parameter_names() -> None:
    assert "METHOD" in _parameter_names("native:fixgeometries")
    assert "METHOD" in _parameter_names("native:exportaddgeometrycolumns")
    assert _parameter_names("native:basicstatisticsforfields")[0] == "INPUT_LAYER"
    assert _parameter_names("native:joinattributesbylocation")[:3] == [
        "INPUT",
        "PREDICATE",
        "JOIN",
    ]
