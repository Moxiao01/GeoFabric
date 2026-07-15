"""安全策略 — 路径白名单 + 函数白名单。"""

from __future__ import annotations

from pathlib import Path

from src.core.config import get_config
from src.core.logging import get_logger

logger = get_logger("qgis.security_policy")


def get_workspace_dir() -> Path:
    """获取工作空间目录。"""
    config = get_config()
    workspace = config.workspace_dir
    workspace.mkdir(parents=True, exist_ok=True)
    return workspace.resolve()


def is_path_allowed(path: str) -> bool:
    """检查路径是否在白名单内。"""
    workspace = get_workspace_dir()
    try:
        resolved = Path(path).resolve()
        allowed = resolved.is_relative_to(workspace)
        if not allowed:
            logger.warning("路径不在工作空间内: %s (工作空间: %s)", resolved, workspace)
        return allowed
    except (ValueError, OSError) as e:
        logger.error("路径检查失败: %s — %s", path, e)
        return False


def sanitize_output_path(path: str) -> str:
    """Resolve an output below ``workspace/output`` and create its parent."""
    output_root = get_config().output_dir.resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    requested = Path(path).expanduser()
    resolved = requested.resolve()
    if not resolved.is_relative_to(output_root):
        resolved = (output_root / requested.name).resolve()
        logger.warning("Output path redirected into workspace/output: %s", resolved)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    return str(resolved)


# 允许的 PyQGIS/processing 函数
_ALLOWED_QGIS_FUNCTIONS: frozenset[str] = frozenset({
    "processing.run", "processing.algorithmHelp",
    "QgsVectorLayer", "QgsRasterLayer", "QgsProject",
    "QgsCoordinateReferenceSystem", "QgsApplication",
    "QgsMapLayerRegistry", "QgsField", "QgsFeature",
    "QgsGeometry", "QgsPointXY", "QgsRectangle",
    "QgsSymbol", "QgsSingleSymbolRenderer",
    "QgsCategorizedSymbolRenderer", "QgsGraduatedSymbolRenderer",
    "QgsRasterShader", "QgsColorRampShader",
    "QgsMarkerSymbol", "QgsLineSymbol", "QgsFillSymbol",
})


def is_function_allowed(func_name: str) -> bool:
    """检查函数是否在白名单内。"""
    return func_name in _ALLOWED_QGIS_FUNCTIONS
