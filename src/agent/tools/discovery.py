"""Tier 2 tools discovered from the active QGIS Processing registry."""

from __future__ import annotations

from langchain_core.tools import StructuredTool

from src.core.logging import get_logger

logger = get_logger("agent.tools.discovery")

_INTENT_TIER2_MAP: dict[str, list[str]] = {
    "vector_buffer": [
        "native:bufferbym",
        "native:offsetline",
        "native:singlesidedbuffer",
    ],
    "vector_overlay": [
        "native:symmetricaldifference",
        "native:clip",
        "native:splitwithlines",
    ],
    "vector_analysis": [
        "native:shortestpathpointtopoint",
        "native:shortestpathlayertopoint",
        "native:serviceareafrompoint",
        "native:serviceareafromlayer",
    ],
    "raster_terrain": [
        "native:ruggednessindex",
        "gdal:tpitopographicpositionindex",
    ],
    "raster_reclass": [
        "native:reclassifybytable",
        "native:reclassifybylayer",
    ],
    "data_reproject": ["native:assignprojection"],
    "data_convert": [
        "gdal:translate",
        "gdal:buildvirtualraster",
        "gdal:merge",
    ],
    "multi_step": [],
}

_INTENT_CUSTOM_TOOLS: dict[str, list[str]] = {
    "multi_step": [
        "qgis_buffer",
        "qgis_clip",
        "qgis_dissolve",
        "qgis_intersection",
        "qgis_union",
        "qgis_reproject",
    ],
}


def discover_tier2_tools(intent: str) -> list[StructuredTool]:
    """Return registered Tier 2 tools for an intent category."""
    tools: list[StructuredTool] = []
    for algorithm_id in _INTENT_TIER2_MAP.get(intent, []):
        tool = _build_algorithm_tool(algorithm_id)
        if tool is not None:
            tools.append(tool)
    logger.debug("Tier 2 discovery (intent=%s): %d tools", intent, len(tools))
    return tools


def _build_algorithm_tool(algorithm_id: str) -> StructuredTool | None:
    """Build a Tier 2 tool only when the algorithm is registered by QGIS."""
    try:
        from qgis.core import QgsApplication
    except ImportError:
        logger.warning("QGIS is unavailable while discovering: %s", algorithm_id)
        return None

    app = QgsApplication.instance()
    registry = QgsApplication.processingRegistry() if app is not None else None
    algorithm = registry.algorithmById(algorithm_id) if registry is not None else None
    if algorithm is None:
        logger.warning("QGIS algorithm is unavailable: %s", algorithm_id)
        return None

    def _generic_executor(**kwargs: object) -> str:
        from src.agent.tools.qgis_tools import _run_algorithm

        return _run_algorithm(algorithm_id, kwargs)

    tool_name = algorithm_id.replace(":", "_").replace(".", "_")
    return StructuredTool.from_function(
        func=_generic_executor,
        name=f"qgis_{tool_name}",
        description=f"QGIS algorithm: {algorithm_id} — {algorithm.displayName()}",
    )
