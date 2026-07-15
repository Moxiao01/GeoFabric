"""QGIS 启动检测。

重构说明：
- main.py 已改为直接创建 QgsApplication，不再创建独立的 QApplication
- 本模块保留作为 QGIS 运行时检测工具，供其他模块调用
- 不再在此处调用 QgsApplication([], False).initQgis()，避免重复初始化
"""

from __future__ import annotations

import os
from pathlib import Path

from PyQt5.QtWidgets import QMessageBox, QWidget

from src.core.logging import get_logger

logger = get_logger("qgis.startup_guard")

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

_DLL_NAME = "qgis_core.dll"

_OSGEO4W_SUBDIRS = ("apps/qgis-ltr", "apps/qgis")


def _resolve_qgis_dir() -> Path | None:
    """从环境变量 QGIS_DIR 解析路径，支持相对路径。"""
    raw = os.environ.get("QGIS_DIR", "").strip()
    if not raw:
        env_path = _PROJECT_ROOT / ".env"
        if env_path.is_file():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith("QGIS_DIR="):
                    raw = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    if not raw:
        return None
    p = Path(raw)
    if not p.is_absolute():
        p = _PROJECT_ROOT / p
    return p.resolve() if p.is_dir() else None


def _find_qgis_prefix() -> str | None:
    """查找 QGIS prefix 路径（包含 bin/qgis_core.dll 的目录）。"""
    base = _resolve_qgis_dir()
    if base is None:
        return None
    if (base / "bin" / _DLL_NAME).is_file():
        return str(base)
    for sub in _OSGEO4W_SUBDIRS:
        candidate = base / sub
        if (candidate / "bin" / _DLL_NAME).is_file():
            return str(candidate)
    return None


def check_qgis_or_abort(parent: QWidget | None = None) -> bool:
    """检测 QGIS 运行时是否可用。

    注意：本函数不再调用 initQgis()。
    QgsApplication 的创建和初始化由 main.py 统一负责。
    本函数仅用于检测 qgis_core 是否可导入。
    """
    qgis_prefix = _find_qgis_prefix()

    if qgis_prefix is None:
        logger.error("QGIS runtime not found (QGIS_DIR=%s)", os.environ.get("QGIS_DIR"))
        QMessageBox.critical(
            parent,
            "QGIS Runtime Not Found",
            "QGIS Agent requires QGIS 3.28+.\n\n"
            "Please set QGIS_DIR in .env to your QGIS installation root.\n\n"
            "The application will now exit.",
        )
        return False

    try:
        os.environ["QGIS_PREFIX_PATH"] = qgis_prefix
        from qgis.core import QgsApplication  # noqa: F401
        logger.info("QGIS runtime available (prefix=%s)", qgis_prefix)
        return True
    except Exception as exc:
        logger.exception("QGIS import failed")
        QMessageBox.critical(
            parent,
            "QGIS Initialization Error",
            f"QGIS was found but failed to import:\n\n{exc}\n\n"
            "The application will now exit.",
        )
        return False
