"""QGIS 算法注册表 — 三级分级工具定义。"""

from __future__ import annotations

from typing import Any


def _algo(
    algo_id: str,
    tier: int,
    category: str,
    subcategory: str,
    display_name: str,
    params: list[dict[str, Any]],
    template: str,
    *,
    triggers_intent: list[str] | None = None,
    description: str = "",
) -> dict[str, Any]:
    """构造算法注册表条目。"""
    entry: dict[str, Any] = {
        "id": algo_id,
        "tier": tier,
        "category": category,
        "subcategory": subcategory,
        "display_name": display_name,
        "params": params,
        "template": template,
    }
    if triggers_intent:
        entry["triggers_intent"] = triggers_intent
    if description:
        entry["description"] = description
    return entry


# ─── Tier 1: 核心工具 (~25 个) ────────────────────────────────────────

ALGORITHMS: dict[str, dict[str, Any]] = {
    # ── 矢量操作 ──────────────────────────────────────────
    "native:buffer": _algo(
        "native:buffer",
        1,
        "vector",
        "buffer",
        "Buffer",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "DISTANCE", "type": "distance", "required": True},
            {"name": "SEGMENTS", "type": "number", "default": 8},
            {"name": "DISSOLVE", "type": "boolean", "default": False},
        ],
        "native_buffer.j2",
        description="Create buffer polygons around input features",
    ),
    "native:clip": _algo(
        "native:clip",
        1,
        "vector",
        "clip",
        "Clip",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "OVERLAY", "type": "source", "required": True},
        ],
        "native_clip.j2",
        description="Clip a vector layer using the polygons of an overlay layer",
    ),
    "native:intersection": _algo(
        "native:intersection",
        1,
        "vector",
        "overlay",
        "Intersection",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "OVERLAY", "type": "source", "required": True},
            {"name": "INPUT_FIELDS", "type": "field_list", "default": []},
            {"name": "OVERLAY_FIELDS", "type": "field_list", "default": []},
        ],
        "native_intersection.j2",
        triggers_intent=["vector_overlay"],
        description="Compute geometric intersection of two layers",
    ),
    "native:union": _algo(
        "native:union",
        1,
        "vector",
        "overlay",
        "Union",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "OVERLAY", "type": "source", "required": True},
        ],
        "native_union.j2",
        triggers_intent=["vector_overlay"],
        description="Compute geometric union of two layers",
    ),
    "native:difference": _algo(
        "native:difference",
        1,
        "vector",
        "overlay",
        "Difference",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "OVERLAY", "type": "source", "required": True},
        ],
        "native_difference.j2",
        triggers_intent=["vector_overlay"],
        description="Compute geometric difference of two layers",
    ),
    "native:dissolve": _algo(
        "native:dissolve",
        1,
        "vector",
        "dissolve",
        "Dissolve",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "FIELD", "type": "field", "default": ""},
        ],
        "native_dissolve.j2",
        triggers_intent=["vector_dissolve"],
        description="Dissolve features based on a field or all features",
    ),
    "native:reprojectlayer": _algo(
        "native:reprojectlayer",
        1,
        "data",
        "reproject",
        "Reproject Layer",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "TARGET_CRS", "type": "crs", "required": True},
        ],
        "native_reproject.j2",
        triggers_intent=["data_reproject"],
        description="Reproject a layer to a different CRS",
    ),
    "native:joinattributesbylocation": _algo(
        "native:joinattributesbylocation",
        1,
        "vector",
        "spatial_join",
        "Spatial Join",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "PREDICATE", "type": "list", "default": [0]},
            {"name": "JOIN", "type": "source", "required": True},
        ],
        "native_spatial_join.j2",
        triggers_intent=["vector_spatial_join"],
        description="Join attributes from one layer to another by spatial relationship",
    ),
    "native:extractbylocation": _algo(
        "native:extractbylocation",
        1,
        "vector",
        "extract",
        "Extract by Location",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "PREDICATE", "type": "list", "default": [0]},
            {"name": "INTERSECT", "type": "source", "required": True},
        ],
        "native_extract_by_location.j2",
        triggers_intent=["vector_extract"],
        description="Extract features that match a spatial predicate",
    ),
    "native:fixgeometries": _algo(
        "native:fixgeometries",
        1,
        "vector",
        "fix",
        "Fix Geometries",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "METHOD", "type": "enum", "default": 1},
        ],
        "native_fix_geometries.j2",
        description="Fix invalid geometries",
    ),
    # ── 栅格操作 ──────────────────────────────────────────
    "gdal:cliprasterbymasklayer": _algo(
        "gdal:cliprasterbymasklayer",
        1,
        "raster",
        "clip",
        "Clip Raster by Mask Layer",
        [
            {"name": "INPUT", "type": "raster", "required": True},
            {"name": "MASK", "type": "source", "required": True},
        ],
        "native_raster_clip.j2",
        triggers_intent=["raster_clip"],
        description="Clip a raster layer by a mask layer",
    ),
    "native:slope": _algo(
        "native:slope",
        1,
        "raster",
        "terrain",
        "Slope",
        [
            {"name": "INPUT", "type": "raster", "required": True},
            {"name": "Z_FACTOR", "type": "number", "default": 1.0},
        ],
        "native_slope.j2",
        triggers_intent=["raster_terrain"],
        description="Calculate slope from DEM raster",
    ),
    "native:aspect": _algo(
        "native:aspect",
        1,
        "raster",
        "terrain",
        "Aspect",
        [
            {"name": "INPUT", "type": "raster", "required": True},
            {"name": "Z_FACTOR", "type": "number", "default": 1.0},
        ],
        "native_aspect.j2",
        triggers_intent=["raster_terrain"],
        description="Calculate aspect from DEM raster",
    ),
    "native:hillshade": _algo(
        "native:hillshade",
        1,
        "raster",
        "terrain",
        "Hillshade",
        [
            {"name": "INPUT", "type": "raster", "required": True},
            {"name": "Z_FACTOR", "type": "number", "default": 1.0},
            {"name": "AZIMUTH", "type": "number", "default": 315},
            {"name": "V_ANGLE", "type": "number", "default": 45},
        ],
        "native_hillshade.j2",
        triggers_intent=["raster_terrain"],
        description="Generate hillshade from DEM raster",
    ),
    "native:reclassifybytable": _algo(
        "native:reclassifybytable",
        1,
        "raster",
        "reclassify",
        "Reclassify by Table",
        [
            {"name": "INPUT_RASTER", "type": "raster", "required": True},
            {"name": "RASTER_BAND", "type": "number", "default": 1},
            {"name": "TABLE", "type": "table", "required": True},
        ],
        "native_reclassify.j2",
        triggers_intent=["raster_reclassify"],
        description="Reclassify raster values using a table",
    ),
    "native:rastercalc": _algo(
        "native:rastercalc",
        1,
        "raster",
        "calc",
        "Raster Calculator",
        [
            {"name": "EXPRESSION", "type": "string", "required": True},
            {"name": "LAYERS", "type": "raster_list", "required": True},
        ],
        "native_raster_calc.j2",
        triggers_intent=["raster_calc"],
        description="Calculate raster values using an expression",
    ),
    # ── 空间统计 ──────────────────────────────────────────
    "native:zonalstatisticsfb": _algo(
        "native:zonalstatisticsfb",
        1,
        "statistics",
        "zonal",
        "Zonal Statistics",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "INPUT_RASTER", "type": "raster", "required": True},
            {"name": "RASTER_BAND", "type": "number", "default": 1},
            {"name": "COLUMN_PREFIX", "type": "string", "default": "_"},
            {"name": "STATISTICS", "type": "list", "default": [2]},
        ],
        "native_zonal_stats.j2",
        triggers_intent=["statistics_zonal"],
        description="Calculate statistics for each zone of a vector layer",
    ),
    "native:exportaddgeometrycolumns": _algo(
        "native:exportaddgeometrycolumns",
        1,
        "statistics",
        "area",
        "Add Geometry Attributes",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "METHOD", "type": "enum", "default": 0},
        ],
        "native_area_calc.j2",
        description="Add geometry attributes (area, perimeter, etc.) to layer",
    ),
    "native:countpointsinpolygon": _algo(
        "native:countpointsinpolygon",
        1,
        "statistics",
        "count",
        "Count Points in Polygon",
        [
            {"name": "POLYGONS", "type": "source", "required": True},
            {"name": "POINTS", "type": "source", "required": True},
            {"name": "FIELD", "type": "string", "default": "NUMPOINTS"},
        ],
        "native_count_points.j2",
        description="Count points in each polygon",
    ),
    "native:basicstatisticsforfields": _algo(
        "native:basicstatisticsforfields",
        1,
        "statistics",
        "basic",
        "Basic Statistics for Fields",
        [
            {"name": "INPUT_LAYER", "type": "source", "required": True},
            {"name": "FIELD_NAME", "type": "field", "required": True},
        ],
        "native_basic_stats.j2",
        description="Calculate basic statistics for a field",
    ),
    # ── 数据管理 ──────────────────────────────────────────
    "native:savefeatures": _algo(
        "native:savefeatures",
        1,
        "data",
        "convert",
        "Save Features",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "OUTPUT", "type": "string", "required": True},
            {"name": "LAYER_NAME", "type": "string", "default": ""},
        ],
        "native_save_features.j2",
        triggers_intent=["data_convert"],
        description="Save features to a file (format conversion)",
    ),
    "native:fieldcalculator": _algo(
        "native:fieldcalculator",
        1,
        "data",
        "field_calc",
        "Field Calculator",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "FIELD_NAME", "type": "string", "required": True},
            {"name": "EXPRESSION", "type": "string", "required": True},
        ],
        "native_field_calc.j2",
        triggers_intent=["data_field_calc"],
        description="Calculate field values using an expression",
    ),
    "native:joinattributestable": _algo(
        "native:joinattributestable",
        1,
        "data",
        "join",
        "Join Attributes Table",
        [
            {"name": "INPUT", "type": "source", "required": True},
            {"name": "FIELD", "type": "field", "required": True},
            {"name": "INPUT_2", "type": "source", "required": True},
            {"name": "FIELD_2", "type": "field", "required": True},
        ],
        "native_join_table.j2",
        description="Join attributes from another table by field",
    ),
}


def get_algorithms_by_tier(tier: int) -> dict[str, dict[str, Any]]:
    """获取指定 Tier 的所有算法。"""
    return {k: v for k, v in ALGORITHMS.items() if v["tier"] == tier}


def get_algorithms_by_category(category: str) -> dict[str, dict[str, Any]]:
    """获取指定类别的所有算法。"""
    return {k: v for k, v in ALGORITHMS.items() if v["category"] == category}


def get_algorithm(algo_id: str) -> dict[str, Any] | None:
    """按 ID 获取算法。"""
    return ALGORITHMS.get(algo_id)
