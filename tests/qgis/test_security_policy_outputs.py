from __future__ import annotations

from src.core import config as config_module
from src.core.config import AppConfig
from src.qgis.security_policy import sanitize_output_path


def test_output_is_forced_under_workspace_output(monkeypatch, tmp_path) -> None:
    workspace = tmp_path / "workspace"
    monkeypatch.setattr(config_module, "_config", AppConfig(workspace_dir=workspace))

    redirected = sanitize_output_path(str(workspace / "not-output" / "result.gpkg"))
    assert redirected == str((workspace / "output" / "result.gpkg").resolve())


def test_nested_output_path_inside_output_is_preserved(monkeypatch, tmp_path) -> None:
    workspace = tmp_path / "workspace"
    monkeypatch.setattr(config_module, "_config", AppConfig(workspace_dir=workspace))
    expected = workspace / "output" / "nested" / "result.tif"

    assert sanitize_output_path(str(expected)) == str(expected.resolve())
    assert expected.parent.is_dir()
