from __future__ import annotations

import json

from src.ui.main_window import _extract_output_paths


def test_extract_output_paths_from_structured_observation(tmp_path) -> None:
    vector = tmp_path / "result.gpkg"
    raster = tmp_path / "surface.tif"
    payload = json.dumps(
        {
            "success": True,
            "outputs": {
                "OUTPUT": str(vector) + "|layername=result",
                "OUTPUT_RASTER": str(raster),
                "COUNT": "3",
            },
        }
    )
    assert _extract_output_paths(payload) == [str(vector), str(raster)]


def test_extract_output_paths_ignores_failure_and_plain_text() -> None:
    assert _extract_output_paths("not json") == []
    assert _extract_output_paths('{"success": false, "outputs": {"OUTPUT": "x.gpkg"}}') == []
