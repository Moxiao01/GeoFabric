from __future__ import annotations

from main import _is_qgis_python


def test_is_qgis_python_accepts_bin_and_apps_layouts(tmp_path) -> None:
    root = tmp_path / "QGIS"
    bin_python = root / "bin" / "python.exe"
    apps_python = root / "apps" / "Python312" / "python.exe"

    assert _is_qgis_python(bin_python, root, apps_python)
    assert _is_qgis_python(apps_python, root, apps_python)
    assert not _is_qgis_python(tmp_path / "python.exe", root, apps_python)
