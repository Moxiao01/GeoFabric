"""
工具箱参数定义。

为每个 Toolbox 条目定义参数列表，供 ToolDialog 动态生成控件。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ParamDef:
    """单个参数的定义。"""

    name: str  # 参数名（英文 key）
    label: str  # 显示标签（中文）
    type: str  # "layer" | "raster_layer" | "float" | "int" | "string" | "choice" | "field"
    required: bool = True
    default: Any = None
    options: list[str] = field(default_factory=list)  # choice 类型的选项
    depends_on: str = ""  # field 类型依赖的图层参数名
    help_text: str = ""  # 参数说明提示


# ── 26 个 Toolbox 条目的参数定义 ──

TOOL_PARAM_DEFS: dict[str, list[ParamDef]] = {
    # ── 矢量分析 ──
    "gdal:buffervectors": [
        ParamDef("input_layer", "输入图层", "layer", required=True),
        ParamDef("distance", "缓冲距离", "float", required=True, default=100.0),
    ],
    "gdal:clipvectorbypolygon": [
        ParamDef("input_layer", "输入图层", "layer", required=True),
        ParamDef("mask_layer", "裁剪图层", "layer", required=True),
    ],
    "saga:intersect": [
        ParamDef("layer_a", "图层A", "layer", required=True),
        ParamDef("layer_b", "图层B", "layer", required=True),
    ],
    "gdal:dissolve": [
        ParamDef("input_layer", "输入图层", "layer", required=True),
        ParamDef("field", "融合字段", "field", required=True, depends_on="input_layer"),
    ],
    "saga:difference": [
        ParamDef("input_layer", "输入图层", "layer", required=True),
        ParamDef("overlay_layer", "叠加图层", "layer", required=True),
    ],
    "saga:convexhull": [
        ParamDef("input_layer", "输入图层", "layer", required=True),
    ],
    "saga:mergevectorlayers": [
        ParamDef("layer_a", "图层A", "layer", required=True),
        ParamDef("layer_b", "图层B", "layer", required=True),
    ],
    # ── 栅格分析 ──
    "saga:reclassifyvaluestable": [
        ParamDef("raster_layer", "输入栅格", "raster_layer", required=True),
        ParamDef(
            "reclass_table",
            "重分类表",
            "string",
            required=True,
            default="0:1,1:2,2:3",
            help_text="格式: 旧值:新值,旧值:新值（如 0:1,1:2,2:3）",
        ),
    ],
    "gdal:rastercalculator": [
        ParamDef("raster_layer", "输入栅格", "raster_layer", required=True),
        ParamDef(
            "expression",
            "计算表达式",
            "string",
            required=True,
            default="data * 1",
            help_text="可用变量: data（栅格数组）",
        ),
    ],
    "gdal:polygonize": [
        ParamDef("raster_layer", "输入栅格", "raster_layer", required=True),
    ],
    # ── 地形分析 ──
    "gdal:slope": [
        ParamDef("dem_layer", "DEM 图层", "raster_layer", required=True),
    ],
    "gdal:aspect": [
        ParamDef("dem_layer", "DEM 图层", "raster_layer", required=True),
    ],
    "gdal:hillshade": [
        ParamDef("dem_layer", "DEM 图层", "raster_layer", required=True),
    ],
    "gdal:contour": [
        ParamDef("dem_layer", "DEM 图层", "raster_layer", required=True),
        ParamDef("interval", "等高距", "float", required=True, default=10.0),
    ],
    # ── 空间统计 ──
    "saga:zonalrasterstatistics": [
        ParamDef("zones_layer", "区域图层", "layer", required=True),
        ParamDef("raster_layer", "值栅格", "raster_layer", required=True),
        ParamDef(
            "stat",
            "统计方式",
            "choice",
            required=True,
            default="mean",
            options=["mean", "sum", "min", "max", "std"],
        ),
    ],
    "saga:polygoncentroids": [
        ParamDef("input_layer", "输入图层", "layer", required=True),
    ],
    # ── 密度分析 ──
    "qgis:heatmapkerneldensityestimation": [
        ParamDef("input_layer", "输入图层", "layer", required=True),
        ParamDef("cell_size", "像素大小", "float", required=True, default=0.001),
        ParamDef("bandwidth", "带宽", "float", required=True, default=0.01),
    ],
    # ── 插值分析 ──
    "qgis:idwinterpolation": [
        ParamDef("input_layer", "输入图层", "layer", required=True),
        ParamDef("value_field", "插值字段", "field", required=True, depends_on="input_layer"),
        ParamDef("cell_size", "像素大小", "float", required=True, default=0.001),
    ],
    "qgis:tininterpolation": [],  # 无实现，回退 AI Agent
    # ── 水文分析 ──
    "saga:fillsinkswangliu": [
        ParamDef("dem_layer", "DEM 图层", "raster_layer", required=True),
    ],
    "saga:catchmentareaflowtracing": [
        ParamDef("dem_layer", "DEM 图层", "raster_layer", required=True),
    ],
    # ── 数据预处理 ──
    "gdal:warpreproject": [
        ParamDef("input_layer", "输入图层", "layer", required=True),
        ParamDef("target_crs", "目标坐标系", "string", required=True, default="EPSG:4326"),
    ],
    "qgis:checkvalidity": [
        ParamDef("input_layer", "输入图层", "layer", required=True),
    ],
    "qgis:advancedpythonfieldcalculator": [
        ParamDef("input_layer", "输入图层", "layer", required=True),
        ParamDef("field_name", "新字段名", "string", required=True, default="new_field"),
        ParamDef(
            "expression",
            "计算表达式",
            "string",
            required=True,
            default="0",
            help_text="可用列名参与计算（pandas eval 语法）",
        ),
    ],
    # ── 网络分析（无实现，回退 AI Agent）──
}


def get_layer_param_names(algorithm_id: str) -> list[str]:
    """获取指定工具中所有 layer/raster_layer 类型参数的名称列表。"""
    params = TOOL_PARAM_DEFS.get(algorithm_id, [])
    return [p.name for p in params if p.type in ("layer", "raster_layer")]
