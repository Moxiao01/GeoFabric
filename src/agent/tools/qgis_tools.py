"""Tier 1 QGIS 工具定义 — 25 个 StructuredTool。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from src.core.logging import get_logger
from src.qgis.security_policy import sanitize_output_path

logger = get_logger("agent.tools.qgis_tools")


class _JsonParsingTool(StructuredTool):
    """Override _parse_input to JSON-parse string inputs from ReAct agent.

    langchain_core's default _parse_input wraps string input as
    {first_field: entire_string}, breaking multi-field schemas.
    """

    def _parse_input(
        self, tool_input: str | dict[str, Any], tool_call_id: str | None = None
    ) -> str | dict[str, Any]:
        if isinstance(tool_input, str) and self.args_schema is not None:
            try:
                parsed = json.loads(tool_input)
                if isinstance(parsed, dict):
                    return parsed
            except (json.JSONDecodeError, TypeError):
                pass
        return super()._parse_input(tool_input, tool_call_id)


# ---------------------------------------------------------------------------
# Pydantic Input Models
# ---------------------------------------------------------------------------


class BufferInput(BaseModel):
    """缓冲区分析输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    distance: float = Field(description="缓冲距离（地图单位）")
    dissolve: bool = Field(default=False, description="是否融合相邻要素")
    segments: int = Field(default=8, description="圆弧段数")
    output_path: str = Field(description="输出文件路径")


class ClipInput(BaseModel):
    """裁剪分析输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    overlay_path: str = Field(description="裁剪要素文件路径")
    output_path: str = Field(description="输出文件路径")


class DissolveInput(BaseModel):
    """融合分析输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    field_name: str = Field(default="", description="融合字段（空=全部融合）")
    output_path: str = Field(description="输出文件路径")


class DifferenceInput(BaseModel):
    """差集分析输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    overlay_path: str = Field(description="叠加要素文件路径")
    output_path: str = Field(description="输出文件路径")


class IntersectionInput(BaseModel):
    """交集分析输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    overlay_path: str = Field(description="叠加要素文件路径")
    output_path: str = Field(description="输出文件路径")


class UnionInput(BaseModel):
    """并集分析输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    overlay_path: str = Field(description="叠加要素文件路径")
    output_path: str = Field(description="输出文件路径")


class CentroidsInput(BaseModel):
    """质心计算输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    output_path: str = Field(description="输出文件路径")


class ConvexHullInput(BaseModel):
    """凸包计算输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    output_path: str = Field(description="输出文件路径")


class BoundingBoxInput(BaseModel):
    """边界框输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    output_path: str = Field(description="输出文件路径")


class ReprojectInput(BaseModel):
    """坐标重投影输入。"""

    input_path: str = Field(description="输入文件路径")
    target_crs: str = Field(description="目标坐标系 EPSG 代码，如 EPSG:4326")
    output_path: str = Field(description="输出文件路径")


class SelectByAttrInput(BaseModel):
    """按属性选择输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    field_name: str = Field(description="字段名")
    operator: str = Field(description="运算符: =, !=, >, <, >=, <=, like, in")
    value: str = Field(description="比较值")
    output_path: str = Field(description="输出文件路径")


class SelectByLocationInput(BaseModel):
    """按位置选择输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    predicate: str = Field(
        default="intersects", description="空间谓词: intersects, contains, within, touches, crosses"
    )
    overlay_path: str = Field(description="参考要素文件路径")
    output_path: str = Field(description="输出文件路径")


class FieldCalculatorInput(BaseModel):
    """字段计算器输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    field_name: str = Field(description="目标字段名")
    expression: str = Field(description="QGIS 表达式")
    field_type: str = Field(default="auto", description="字段类型: auto, integer, real, string")
    output_path: str = Field(description="输出文件路径")


class SlopeInput(BaseModel):
    """坡度分析输入。"""

    input_path: str = Field(description="输入 DEM 栅格路径")
    z_factor: float = Field(default=1.0, description="Z 因子")
    output_path: str = Field(description="输出栅格路径")


class AspectInput(BaseModel):
    """坡向分析输入。"""

    input_path: str = Field(description="输入 DEM 栅格路径")
    output_path: str = Field(description="输出栅格路径")


class HillshadeInput(BaseModel):
    """山体阴影输入。"""

    input_path: str = Field(description="输入 DEM 栅格路径")
    azimuth: float = Field(default=315.0, description="太阳方位角")
    altitude: float = Field(default=45.0, description="太阳高度角")
    output_path: str = Field(description="输出栅格路径")


class ContourInput(BaseModel):
    """等高线生成输入。"""

    input_path: str = Field(description="输入 DEM 栅格路径")
    interval: float = Field(description="等高距")
    output_path: str = Field(description="输出矢量路径")


class RasterCalcInput(BaseModel):
    """栅格计算器输入。"""

    input_path: str = Field(description="输入栅格文件路径")
    expression: str = Field(description="栅格计算表达式，用 A 代替输入栅格")
    output_path: str = Field(description="输出栅格路径")


class RasterReprojectInput(BaseModel):
    """栅格重投影输入。"""

    input_path: str = Field(description="输入栅格文件路径")
    target_crs: str = Field(description="目标坐标系 EPSG 代码")
    output_path: str = Field(description="输出栅格路径")


class PolygonizeInput(BaseModel):
    """矢量化输入。"""

    input_path: str = Field(description="输入栅格文件路径")
    output_path: str = Field(description="输出矢量路径")


class RasterizeInput(BaseModel):
    """栅格化输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    field_name: str = Field(description="栅格化字段")
    resolution: float = Field(description="输出分辨率（地图单位）")
    output_path: str = Field(description="输出栅格路径")


class ZonalStatsInput(BaseModel):
    """分区统计输入。"""

    input_path: str = Field(description="输入矢量文件路径（分区）")
    raster_path: str = Field(description="输入栅格文件路径（值）")
    stat: str = Field(default="mean", description="统计类型: mean, sum, min, max, count, stdev")
    output_path: str = Field(description="输出文件路径")


class NearInput(BaseModel):
    """最近要素距离输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    near_path: str = Field(description="目标要素文件路径")
    hub_field: str = Field(
        default="", description="Hub identifier field; blank selects the first field"
    )
    output_path: str = Field(description="输出文件路径")


class JoinByLocInput(BaseModel):
    """空间连接输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    join_path: str = Field(description="连接要素文件路径")
    predicate: str = Field(default="intersects", description="空间谓词")
    output_path: str = Field(description="输出文件路径")


class ExportToCsvInput(BaseModel):
    """导出 CSV 输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    output_path: str = Field(description="输出 CSV 路径")
    include_geometry: bool = Field(default=False, description="是否包含 WKT 几何列")


class ListLayersInput(BaseModel):
    """列出已加载图层输入（无参数）。"""

    pass


class LayerInfoInput(BaseModel):
    """查询图层字段信息输入。"""

    layer_name: str = Field(description="图层名称（来自 qgis_list_layers 结果）")


class FilterByCentroidInput(BaseModel):
    """按质心坐标筛选输入。"""

    input_path: str = Field(description="输入矢量文件路径")
    coord: str = Field(default="y", description="坐标轴: x=经度, y=纬度")
    operator: str = Field(default=">", description="运算符: >, <, >=, <=, =, !=")
    value: float = Field(description="坐标阈值")
    output_path: str = Field(description="输出文件路径")


# ---------------------------------------------------------------------------
# Execution Functions
# ---------------------------------------------------------------------------


def _run_algorithm(algorithm_id: str, params: dict[str, object]) -> str:
    """Run a registered QGIS algorithm and return a machine-readable observation."""
    from qgis.core import QgsApplication

    if not QgsApplication.instance():
        raise RuntimeError("QGIS is not initialized")

    registry_factory = getattr(QgsApplication, "processingRegistry", None)
    if callable(registry_factory):
        registry = registry_factory()
        if registry is not None and registry.algorithmById(algorithm_id) is None:
            return json.dumps(
                {
                    "success": False,
                    "algorithm": algorithm_id,
                    "error": f"QGIS algorithm is unavailable: {algorithm_id}",
                },
                ensure_ascii=False,
            )

    safe_params = dict(params)
    for key, value in tuple(safe_params.items()):
        if (
            (key == "OUTPUT" or key.startswith("OUTPUT_"))
            and isinstance(value, str)
            and value not in {"TEMPORARY_OUTPUT", "memory:"}
        ):
            safe_params[key] = sanitize_output_path(value)

    import processing

    logger.info("Run algorithm: %s", algorithm_id)
    try:
        result = processing.run(algorithm_id, safe_params)
        outputs = result if isinstance(result, dict) else {"OUTPUT": result}
        serializable = {key: str(value) for key, value in outputs.items()}
        logger.info("Algorithm completed: %s", algorithm_id)
        return json.dumps(
            {"success": True, "algorithm": algorithm_id, "outputs": serializable},
            ensure_ascii=False,
        )
    except Exception as exc:
        logger.error("Algorithm failed: %s - %s", algorithm_id, exc)
        return json.dumps(
            {
                "success": False,
                "algorithm": algorithm_id,
                "error": f"\u5de5\u5177\u6267\u884c\u5931\u8d25: {algorithm_id} \u2014 {exc}",
            },
            ensure_ascii=False,
        )


def _load_vector(path: str):
    """加载矢量图层。"""
    from qgis.core import QgsVectorLayer

    layer = QgsVectorLayer(path, Path(path).stem, "ogr")
    if not layer.isValid():
        raise ValueError(f"无法加载矢量图层: {path}")
    return layer


def _load_raster(path: str):
    """加载栅格图层。"""
    from qgis.core import QgsRasterLayer

    layer = QgsRasterLayer(path, Path(path).stem)
    if not layer.isValid():
        raise ValueError(f"无法加载栅格图层: {path}")
    return layer


# --- Vector Tools ---


def _buffer(
    input_path: str, distance: float, dissolve: bool, segments: int, output_path: str
) -> str:
    layer = _load_vector(input_path)
    return _run_algorithm(
        "native:buffer",
        {
            "INPUT": layer,
            "DISTANCE": distance,
            "SEGMENTS": segments,
            "DISSOLVE": dissolve,
            "OUTPUT": output_path,
        },
    )


def _clip(input_path: str, overlay_path: str, output_path: str) -> str:
    source = _load_vector(input_path)
    overlay = _load_vector(overlay_path)
    return _run_algorithm(
        "native:clip",
        {
            "INPUT": source,
            "OVERLAY": overlay,
            "OUTPUT": output_path,
        },
    )


def _dissolve(input_path: str, field_name: str, output_path: str) -> str:
    layer = _load_vector(input_path)
    return _run_algorithm(
        "native:dissolve",
        {
            "INPUT": layer,
            "FIELD": field_name,
            "OUTPUT": output_path,
        },
    )


def _difference(input_path: str, overlay_path: str, output_path: str) -> str:
    source = _load_vector(input_path)
    overlay = _load_vector(overlay_path)
    return _run_algorithm(
        "native:difference",
        {
            "INPUT": source,
            "OVERLAY": overlay,
            "OUTPUT": output_path,
        },
    )


def _intersection(input_path: str, overlay_path: str, output_path: str) -> str:
    source = _load_vector(input_path)
    overlay = _load_vector(overlay_path)
    return _run_algorithm(
        "native:intersection",
        {
            "INPUT": source,
            "OVERLAY": overlay,
            "OUTPUT": output_path,
        },
    )


def _union(input_path: str, overlay_path: str, output_path: str) -> str:
    source = _load_vector(input_path)
    overlay = _load_vector(overlay_path)
    return _run_algorithm(
        "native:union",
        {
            "INPUT": source,
            "OVERLAY": overlay,
            "OUTPUT": output_path,
        },
    )


def _centroids(input_path: str, output_path: str) -> str:
    layer = _load_vector(input_path)
    return _run_algorithm(
        "native:centroids",
        {
            "INPUT": layer,
            "OUTPUT": output_path,
        },
    )


def _convex_hull(input_path: str, output_path: str) -> str:
    layer = _load_vector(input_path)
    return _run_algorithm(
        "native:convexhull",
        {
            "INPUT": layer,
            "OUTPUT": output_path,
        },
    )


def _bounding_box(input_path: str, output_path: str) -> str:
    layer = _load_vector(input_path)
    return _run_algorithm(
        "native:boundingboxes",
        {
            "INPUT": layer,
            "OUTPUT": output_path,
        },
    )


def _reproject(input_path: str, target_crs: str, output_path: str) -> str:
    layer = _load_vector(input_path)
    return _run_algorithm(
        "native:reprojectlayer",
        {
            "INPUT": layer,
            "TARGET_CRS": target_crs,
            "OUTPUT": output_path,
        },
    )


def _select_by_attr(
    input_path: str, field_name: str, operator: str, value: str, output_path: str
) -> str:
    layer = _load_vector(input_path)
    op_map = {
        "=": 0,
        "!=": 1,
        ">": 2,
        ">=": 3,
        "<": 4,
        "<=": 5,
        "like": 7,
        "in": 7,
        "is null": 8,
        "is not null": 9,
    }
    return _run_algorithm(
        "native:extractbyattribute",
        {
            "INPUT": layer,
            "FIELD": field_name,
            "OPERATOR": op_map.get(operator, 0),
            "VALUE": value,
            "OUTPUT": output_path,
        },
    )


def _select_by_loc(input_path: str, predicate: str, overlay_path: str, output_path: str) -> str:
    layer = _load_vector(input_path)
    overlay = _load_vector(overlay_path)
    predicate_map = {
        "intersects": 0,
        "contains": 1,
        "disjoint": 2,
        "equals": 3,
        "touches": 4,
        "overlaps": 5,
        "within": 6,
        "crosses": 7,
    }
    return _run_algorithm(
        "native:extractbylocation",
        {
            "INPUT": layer,
            "PREDICATE": [predicate_map.get(predicate.lower(), 0)],
            "INTERSECT": overlay,
            "OUTPUT": output_path,
        },
    )


def _field_calculator(
    input_path: str, field_name: str, expression: str, field_type: str, output_path: str
) -> str:
    layer = _load_vector(input_path)
    type_map = {"real": 0, "integer": 1, "string": 2, "auto": 2}
    return _run_algorithm(
        "native:fieldcalculator",
        {
            "INPUT": layer,
            "FIELD_NAME": field_name,
            "FORMULA": expression,
            "FIELD_TYPE": type_map.get(field_type.lower(), 2),
            "OUTPUT": output_path,
        },
    )


# --- Raster Tools ---


def _slope(input_path: str, z_factor: float, output_path: str) -> str:
    layer = _load_raster(input_path)
    return _run_algorithm(
        "native:slope",
        {
            "INPUT": layer,
            "Z_FACTOR": z_factor,
            "OUTPUT": output_path,
        },
    )


def _aspect(input_path: str, output_path: str, z_factor: float = 1.0) -> str:
    layer = _load_raster(input_path)
    return _run_algorithm(
        "native:aspect",
        {
            "INPUT": layer,
            "Z_FACTOR": z_factor,
            "OUTPUT": output_path,
        },
    )


def _hillshade(input_path: str, azimuth: float, altitude: float, output_path: str) -> str:
    layer = _load_raster(input_path)
    return _run_algorithm(
        "native:hillshade",
        {
            "INPUT": layer,
            "Z_FACTOR": 1.0,
            "AZIMUTH": azimuth,
            "V_ANGLE": altitude,
            "OUTPUT": output_path,
        },
    )


def _contour(input_path: str, interval: float, output_path: str) -> str:
    layer = _load_raster(input_path)
    return _run_algorithm(
        "gdal:contour",
        {
            "INPUT": layer,
            "INTERVAL": interval,
            "OUTPUT": output_path,
        },
    )


def _raster_calc(input_path: str, expression: str, output_path: str) -> str:
    layer = _load_raster(input_path)
    return _run_algorithm(
        "gdal:rastercalculator",
        {
            "INPUT_A": layer,
            "BAND_A": 1,
            "FORMULA": expression.replace("A", "A"),
            "OUTPUT": output_path,
        },
    )


def _raster_reproject(input_path: str, target_crs: str, output_path: str) -> str:
    layer = _load_raster(input_path)
    return _run_algorithm(
        "gdal:warpreproject",
        {
            "INPUT": layer,
            "TARGET_CRS": target_crs,
            "OUTPUT": output_path,
        },
    )


def _polygonize(input_path: str, output_path: str) -> str:
    layer = _load_raster(input_path)
    return _run_algorithm(
        "gdal:polygonize",
        {
            "INPUT": layer,
            "OUTPUT": output_path,
        },
    )


def _rasterize(input_path: str, field_name: str, resolution: float, output_path: str) -> str:
    layer = _load_vector(input_path)
    return _run_algorithm(
        "gdal:rasterize",
        {
            "INPUT": layer,
            "FIELD": field_name,
            "BURN": 0,
            "USE_Z": False,
            "UNITS": 1,
            "WIDTH": resolution,
            "HEIGHT": resolution,
            "EXTENT": layer.extent(),
            "NODATA": 0,
            "DATA_TYPE": 5,
            "OUTPUT": output_path,
        },
    )


def _zonal_stats(input_path: str, raster_path: str, stat: str, output_path: str) -> str:
    zones = _load_vector(input_path)
    raster = _load_raster(raster_path)
    # QGIS 3.44 native:zonalstatisticsfb enum order:
    # count, sum, mean, median, stdev, min, max, range, minority, majority, variety, variance.
    stat_map = {
        "count": 0,
        "sum": 1,
        "mean": 2,
        "median": 3,
        "stdev": 4,
        "stddev": 4,
        "min": 5,
        "max": 6,
        "range": 7,
        "minority": 8,
        "majority": 9,
        "variety": 10,
        "variance": 11,
    }
    return _run_algorithm(
        "native:zonalstatisticsfb",
        {
            "INPUT": zones,
            "INPUT_RASTER": raster,
            "RASTER_BAND": 1,
            "COLUMN_PREFIX": "_",
            "STATISTICS": [stat_map.get(stat.lower(), 2)],
            "OUTPUT": output_path,
        },
    )


# --- Cross-domain Tools ---


def _near(input_path: str, near_path: str, output_path: str, hub_field: str = "") -> str:
    layer = _load_vector(input_path)
    near_layer = _load_vector(near_path)
    selected_field = hub_field.strip()
    if not selected_field:
        selected_field = next((field.name() for field in near_layer.fields()), "")
    if not selected_field:
        return json.dumps(
            {
                "success": False,
                "algorithm": "qgis:distancetonearesthubpoints",
                "error": "Nearest-hub analysis requires a field in the hub layer.",
            },
            ensure_ascii=False,
        )
    return _run_algorithm(
        "qgis:distancetonearesthubpoints",
        {
            "INPUT": layer,
            "HUBS": near_layer,
            "FIELD": selected_field,
            "UNIT": 0,  # meters
            "OUTPUT": output_path,
        },
    )


def _join_by_loc(input_path: str, join_path: str, predicate: str, output_path: str) -> str:
    layer = _load_vector(input_path)
    join_layer = _load_vector(join_path)
    predicate_map = {
        "intersects": 0,
        "contains": 1,
        "equals": 2,
        "touches": 3,
        "overlaps": 4,
        "within": 5,
        "crosses": 6,
    }
    return _run_algorithm(
        "native:joinattributesbylocation",
        {
            "INPUT": layer,
            "JOIN": join_layer,
            "PREDICATE": [predicate_map.get(predicate.lower(), 0)],
            "OUTPUT": output_path,
        },
    )


def _export_to_csv(input_path: str, output_path: str, include_geometry: bool) -> str:
    layer = _load_vector(input_path)
    geom_opt = "GEOMETRY=AS_WKT" if include_geometry else "GEOMETRY=NONE"
    return _run_algorithm(
        "native:savefeatures",
        {
            "INPUT": layer,
            "OUTPUT": output_path,
            "LAYER_OPTIONS": geom_opt,
        },
    )


def _list_layers() -> str:
    """列出当前 QGIS 项目中所有已加载的图层。"""
    from qgis.core import QgsProject

    project = QgsProject.instance()
    if project is None:
        return "没有打开的 QGIS 项目"

    layers = project.mapLayers()
    if not layers:
        return "当前项目没有已加载的图层"

    result_lines = []
    for _layer_id, layer in layers.items():
        geom_type = layer.type()
        type_name = {0: "矢量", 1: "栅格", 2: "插件"}.get(geom_type, "未知")
        source = layer.source()
        name = layer.name()
        result_lines.append(f"- {name} ({type_name}): {source}")

    return "已加载图层:\n" + "\n".join(result_lines)


def _layer_info(layer_name: str) -> str:
    """查询已加载图层的字段信息和基本统计。"""
    from qgis.core import QgsProject, QgsVectorLayer

    project = QgsProject.instance()
    if project is None:
        return "没有打开的 QGIS 项目"

    target = None
    for _lid, layer in project.mapLayers().items():
        if layer.name() == layer_name:
            target = layer
            break

    if target is None:
        return f"未找到图层: {layer_name}"

    if not isinstance(target, QgsVectorLayer):
        return f"{layer_name} 是栅格图层，没有属性字段"

    fields = target.fields()
    feat_count = target.featureCount()
    geom_type = target.geometryType()
    type_names = {0: "点", 1: "线", 2: "面", 3: "未知", 4: "无几何"}
    crs = target.crs().authid()

    field_list = ", ".join(f"{f.name()}({f.typeName()})" for f in fields)
    return (
        f"图层: {layer_name}\n"
        f"要素数: {feat_count}, 几何类型: {type_names.get(geom_type, '未知')}, "
        f"坐标系: {crs}\n"
        f"字段: {field_list}"
    )


# ---------------------------------------------------------------------------
# StructuredTool Factory
# ---------------------------------------------------------------------------


def get_tier1_tools() -> list[StructuredTool]:
    """返回 25 个 Tier 1 StructuredTool。"""
    tools = [
        _JsonParsingTool.from_function(
            coroutine=None,
            func=_buffer,
            name="qgis_buffer",
            description="创建矢量要素的缓冲区。输入: 矢量路径、距离、是否融合、输出路径",
            args_schema=BufferInput,
        ),
        _JsonParsingTool.from_function(
            func=_clip,
            name="qgis_clip",
            description="用裁剪要素裁剪输入矢量图层",
            args_schema=ClipInput,
        ),
        _JsonParsingTool.from_function(
            func=_dissolve,
            name="qgis_dissolve",
            description="按字段融合相邻矢量要素",
            args_schema=DissolveInput,
        ),
        _JsonParsingTool.from_function(
            func=_difference,
            name="qgis_difference",
            description="计算两个矢量图层的差集",
            args_schema=DifferenceInput,
        ),
        _JsonParsingTool.from_function(
            func=_intersection,
            name="qgis_intersection",
            description="计算两个矢量图层的交集",
            args_schema=IntersectionInput,
        ),
        _JsonParsingTool.from_function(
            func=_union,
            name="qgis_union",
            description="合并两个矢量图层",
            args_schema=UnionInput,
        ),
        _JsonParsingTool.from_function(
            func=_centroids,
            name="qgis_centroids",
            description="计算矢量要素的质心点",
            args_schema=CentroidsInput,
        ),
        _JsonParsingTool.from_function(
            func=_convex_hull,
            name="qgis_convex_hull",
            description="计算矢量要素的凸包",
            args_schema=ConvexHullInput,
        ),
        _JsonParsingTool.from_function(
            func=_bounding_box,
            name="qgis_bounding_box",
            description="计算矢量要素的最小边界框",
            args_schema=BoundingBoxInput,
        ),
        _JsonParsingTool.from_function(
            func=_reproject,
            name="qgis_reproject",
            description="将矢量图层重投影到指定坐标系",
            args_schema=ReprojectInput,
        ),
        _JsonParsingTool.from_function(
            func=_select_by_attr,
            name="qgis_select_by_attribute",
            description="按属性条件筛选矢量要素",
            args_schema=SelectByAttrInput,
        ),
        _JsonParsingTool.from_function(
            func=_select_by_loc,
            name="qgis_select_by_location",
            description="按空间关系筛选矢量要素",
            args_schema=SelectByLocationInput,
        ),
        _JsonParsingTool.from_function(
            func=_field_calculator,
            name="qgis_field_calculator",
            description="使用 QGIS 表达式计算字段值",
            args_schema=FieldCalculatorInput,
        ),
        _JsonParsingTool.from_function(
            func=_slope,
            name="qgis_slope",
            description="从 DEM 栅格生成坡度图",
            args_schema=SlopeInput,
        ),
        _JsonParsingTool.from_function(
            func=_aspect,
            name="qgis_aspect",
            description="从 DEM 栅格生成坡向图",
            args_schema=AspectInput,
        ),
        _JsonParsingTool.from_function(
            func=_hillshade,
            name="qgis_hillshade",
            description="从 DEM 栅格生成山体阴影图",
            args_schema=HillshadeInput,
        ),
        _JsonParsingTool.from_function(
            func=_contour,
            name="qgis_contour",
            description="从 DEM 栅格生成等高线",
            args_schema=ContourInput,
        ),
        _JsonParsingTool.from_function(
            func=_raster_calc,
            name="qgis_raster_calculator",
            description="栅格代数运算",
            args_schema=RasterCalcInput,
        ),
        _JsonParsingTool.from_function(
            func=_raster_reproject,
            name="qgis_raster_reproject",
            description="将栅格重投影到指定坐标系",
            args_schema=RasterReprojectInput,
        ),
        _JsonParsingTool.from_function(
            func=_polygonize,
            name="qgis_polygonize",
            description="将栅格转换为多边形矢量",
            args_schema=PolygonizeInput,
        ),
        _JsonParsingTool.from_function(
            func=_rasterize,
            name="qgis_rasterize",
            description="将矢量转换为栅格",
            args_schema=RasterizeInput,
        ),
        _JsonParsingTool.from_function(
            func=_zonal_stats,
            name="qgis_zonal_statistics",
            description="按矢量分区统计栅格值",
            args_schema=ZonalStatsInput,
        ),
        _JsonParsingTool.from_function(
            func=_near,
            name="qgis_nearest_distance",
            description="计算每个要素到最近目标要素的距离",
            args_schema=NearInput,
        ),
        _JsonParsingTool.from_function(
            func=_join_by_loc,
            name="qgis_join_by_location",
            description="按空间关系连接两个矢量图层的属性",
            args_schema=JoinByLocInput,
        ),
        _JsonParsingTool.from_function(
            func=_export_to_csv,
            name="qgis_export_csv",
            description="将矢量属性表导出为 CSV 文件",
            args_schema=ExportToCsvInput,
        ),
        _JsonParsingTool.from_function(
            func=_list_layers,
            name="qgis_list_layers",
            description=(
                "列出当前 QGIS 项目中所有已加载的图层。"
                "当用户没有指定文件路径时，先调用此工具获取已加载图层列表。"
            ),
            args_schema=ListLayersInput,
        ),
        _JsonParsingTool.from_function(
            func=_layer_info,
            name="qgis_layer_info",
            description=(
                "查询已加载图层的字段名、字段类型、要素数、几何类型、坐标系。"
                "需要先用 qgis_list_layers 获取图层名称。"
            ),
            args_schema=LayerInfoInput,
        ),
    ]
    return tools
