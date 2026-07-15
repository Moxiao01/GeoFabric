"""Toolbox-facing QGIS algorithm catalog.

The executable Tier 1 registry lives in :mod:`src.qgis.algorithms`.  This module
adds localized UI metadata and a small, verified Tier 2 catalog without keeping a
second set of executable code templates.  Runtime parameter widgets are always
built from the active QGIS Processing registry.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from src.qgis.algorithms import ALGORITHMS


@dataclass(frozen=True)
class AlgorithmParam:
    """Compatibility view of an algorithm parameter."""

    name: str
    description: str
    param_type: str
    required: bool = True
    default: object | None = None


@dataclass(frozen=True)
class AlgorithmInfo:
    """Localized algorithm metadata used by the Toolbox and intent search."""

    id: str
    name: str
    category: str
    description: str
    tier: int = 1
    params: list[AlgorithmParam] = field(default_factory=list)
    code_template: str = ""
    trigger_words: list[str] = field(default_factory=list)


_CATEGORY_LABELS = {
    "vector": "矢量分析",
    "raster": "栅格分析",
    "statistics": "空间统计",
    "data": "数据预处理",
}

_DISPLAY_NAMES = {
    "native:buffer": "缓冲区分析",
    "native:clip": "矢量裁剪",
    "native:intersection": "求交",
    "native:union": "联合",
    "native:difference": "差集",
    "native:dissolve": "融合",
    "native:reprojectlayer": "矢量重投影",
    "native:joinattributesbylocation": "按位置连接属性",
    "native:extractbylocation": "按位置提取",
    "native:fixgeometries": "修复几何",
    "gdal:cliprasterbymasklayer": "按掩膜裁剪栅格",
    "native:slope": "坡度分析",
    "native:aspect": "坡向分析",
    "native:hillshade": "山体阴影",
    "native:reclassifybytable": "按表重分类",
    "native:rastercalc": "栅格计算器",
    "native:zonalstatisticsfb": "分区统计",
    "native:exportaddgeometrycolumns": "添加几何属性",
    "native:countpointsinpolygon": "面内点计数",
    "native:basicstatisticsforfields": "字段基本统计",
    "native:savefeatures": "保存/转换要素",
    "native:fieldcalculator": "字段计算器",
    "native:joinattributestable": "按字段连接属性表",
}

_TRIGGER_WORDS = {
    "native:buffer": ["缓冲区", "buffer", "缓冲"],
    "native:clip": ["裁剪", "clip"],
    "native:intersection": ["求交", "intersection", "相交"],
    "native:union": ["联合", "union", "合并范围"],
    "native:difference": ["差集", "difference", "擦除"],
    "native:dissolve": ["融合", "dissolve"],
    "native:reprojectlayer": ["重投影", "reproject", "坐标转换"],
    "native:joinattributesbylocation": ["空间连接", "按位置连接", "spatial join"],
    "native:extractbylocation": ["按位置提取", "select by location"],
    "native:fixgeometries": ["修复几何", "fix geometry"],
    "native:slope": ["坡度", "slope"],
    "native:aspect": ["坡向", "aspect"],
    "native:hillshade": ["山体阴影", "hillshade"],
    "native:zonalstatisticsfb": ["分区统计", "区域统计", "zonal statistics"],
    "native:fieldcalculator": ["字段计算", "field calculator"],
}


def _tier1_algorithm(algorithm_id: str, entry: dict[str, object]) -> AlgorithmInfo:
    params = [
        AlgorithmParam(
            name=str(param["name"]),
            description=str(param["name"]),
            param_type=str(param.get("type", "string")),
            required=bool(param.get("required", False)),
            default=param.get("default"),
        )
        for param in entry.get("params", [])
    ]
    words = list(_TRIGGER_WORDS.get(algorithm_id, []))
    words.extend(str(value) for value in entry.get("triggers_intent", []))
    return AlgorithmInfo(
        id=algorithm_id,
        name=_DISPLAY_NAMES.get(algorithm_id, str(entry["display_name"])),
        category=_CATEGORY_LABELS.get(str(entry["category"]), str(entry["category"])),
        description=str(entry.get("description", "")),
        tier=int(entry.get("tier", 1)),
        params=params,
        trigger_words=list(dict.fromkeys(words)),
    )


TIER1_ALGORITHMS = [
    _tier1_algorithm(algorithm_id, entry)
    for algorithm_id, entry in ALGORITHMS.items()
    if int(entry.get("tier", 1)) == 1
]

# IDs and parameter names below were verified against QGIS 3.44.11's active
# Processing registry.  They are UI/discovery metadata; execution still asks
# QGIS for the live parameter definitions.
TIER2_ALGORITHMS = [
    AlgorithmInfo(
        "native:centroids",
        "质心",
        "矢量分析",
        "为每个输入要素创建质心点",
        2,
        [AlgorithmParam("INPUT", "输入图层", "source")],
        trigger_words=["质心", "centroid"],
    ),
    AlgorithmInfo(
        "native:convexhull",
        "凸包",
        "矢量分析",
        "生成输入要素的最小凸多边形",
        2,
        [AlgorithmParam("INPUT", "输入图层", "source")],
        trigger_words=["凸包", "convex hull"],
    ),
    AlgorithmInfo(
        "native:boundingboxes",
        "边界框",
        "矢量分析",
        "为输入要素生成最小轴对齐边界框",
        2,
        [AlgorithmParam("INPUT", "输入图层", "source")],
        trigger_words=["边界框", "bounding box"],
    ),
    AlgorithmInfo(
        "gdal:polygonize",
        "栅格转面",
        "栅格分析",
        "将栅格像元区域转换为矢量多边形",
        2,
        [
            AlgorithmParam("INPUT", "输入栅格", "raster"),
            AlgorithmParam("BAND", "波段", "number", default=1),
        ],
        trigger_words=["栅格转矢量", "polygonize"],
    ),
    AlgorithmInfo(
        "gdal:rasterize",
        "矢量栅格化",
        "栅格分析",
        "将矢量要素烧写到栅格数据集",
        2,
        [AlgorithmParam("INPUT", "输入矢量", "source")],
        trigger_words=["栅格化", "rasterize"],
    ),
    AlgorithmInfo(
        "gdal:contour",
        "等高线",
        "地形分析",
        "从 DEM 提取等值线",
        2,
        [
            AlgorithmParam("INPUT", "输入 DEM", "raster"),
            AlgorithmParam("INTERVAL", "等高距", "number"),
        ],
        trigger_words=["等高线", "contour"],
    ),
    AlgorithmInfo(
        "qgis:distancetonearesthubpoints",
        "最近中心距离",
        "空间统计",
        "计算每个要素到最近中心的距离",
        2,
        [
            AlgorithmParam("INPUT", "输入图层", "source"),
            AlgorithmParam("HUBS", "中心图层", "source"),
        ],
        trigger_words=["最近距离", "nearest hub"],
    ),
    AlgorithmInfo(
        "qgis:heatmapkerneldensityestimation",
        "核密度估计",
        "密度分析",
        "根据点要素生成核密度热力栅格",
        2,
        [
            AlgorithmParam("INPUT", "输入点图层", "source"),
            AlgorithmParam("RADIUS", "搜索半径", "distance"),
        ],
        trigger_words=["核密度", "热力图", "heatmap"],
    ),
    AlgorithmInfo(
        "qgis:idwinterpolation",
        "IDW 插值",
        "插值分析",
        "使用反距离加权法生成插值栅格",
        2,
        [AlgorithmParam("INTERPOLATION_DATA", "插值数据定义", "string")],
        trigger_words=["IDW", "反距离加权", "插值"],
    ),
    AlgorithmInfo(
        "qgis:tininterpolation",
        "TIN 插值",
        "插值分析",
        "使用三角网生成插值栅格",
        2,
        [AlgorithmParam("INTERPOLATION_DATA", "插值数据定义", "string")],
        trigger_words=["TIN", "三角网插值"],
    ),
    AlgorithmInfo(
        "native:fillsinkswangliu",
        "DEM 填洼",
        "水文分析",
        "填充 DEM 洼地并生成流向和流域结果",
        2,
        [AlgorithmParam("INPUT", "输入 DEM", "raster")],
        trigger_words=["填洼", "fill sinks", "水文"],
    ),
    AlgorithmInfo(
        "native:shortestpathpointtopoint",
        "点到点最短路径",
        "网络分析",
        "沿线网络计算两点之间的最短或最快路径",
        2,
        [
            AlgorithmParam("INPUT", "网络图层", "source"),
            AlgorithmParam("START_POINT", "起点", "point"),
            AlgorithmParam("END_POINT", "终点", "point"),
        ],
        trigger_words=["最短路径", "shortest path", "路线"],
    ),
    AlgorithmInfo(
        "native:serviceareafrompoint",
        "服务区",
        "网络分析",
        "计算从指定点出发可到达的网络服务范围",
        2,
        [
            AlgorithmParam("INPUT", "网络图层", "source"),
            AlgorithmParam("START_POINT", "起点", "point"),
            AlgorithmParam("TRAVEL_COST", "出行成本", "number"),
        ],
        trigger_words=["服务区", "service area", "可达性"],
    ),
    AlgorithmInfo(
        "native:voronoipolygons",
        "Voronoi 多边形",
        "网络分析",
        "根据点生成泰森多边形",
        2,
        [AlgorithmParam("INPUT", "输入点图层", "source")],
        trigger_words=["泰森多边形", "voronoi"],
    ),
]

ALL_ALGORITHMS: list[AlgorithmInfo] = TIER1_ALGORITHMS + TIER2_ALGORITHMS
ALGORITHM_MAP: dict[str, AlgorithmInfo] = {algorithm.id: algorithm for algorithm in ALL_ALGORITHMS}

TRIGGER_MAP: dict[str, list[AlgorithmInfo]] = {}
for algorithm in ALL_ALGORITHMS:
    for word in algorithm.trigger_words:
        TRIGGER_MAP.setdefault(word.lower(), []).append(algorithm)


def find_algorithm_by_intent(intent_text: str) -> list[AlgorithmInfo]:
    """Return catalog entries ranked by localized trigger-word matches."""

    intent_lower = intent_text.lower()
    matches: list[tuple[int, AlgorithmInfo]] = []
    for algorithm in ALL_ALGORITHMS:
        score = sum(word.lower() in intent_lower for word in algorithm.trigger_words)
        if score:
            matches.append((score, algorithm))
    matches.sort(key=lambda item: (-item[0], item[1].tier, item[1].name))
    return [algorithm for _, algorithm in matches]


def get_algorithms_by_category(category: str) -> list[AlgorithmInfo]:
    """Return algorithms in one localized category."""

    return [algorithm for algorithm in ALL_ALGORITHMS if algorithm.category == category]


def get_algorithms_by_tier(tier: int) -> list[AlgorithmInfo]:
    """Return algorithms in one exposure tier."""

    return [algorithm for algorithm in ALL_ALGORITHMS if algorithm.tier == tier]


def get_all_categories(tier: int | None = None) -> list[str]:
    """Return categories in stable display order, optionally filtered by tier."""

    algorithms = ALL_ALGORITHMS if tier is None else get_algorithms_by_tier(tier)
    return list(dict.fromkeys(algorithm.category for algorithm in algorithms))


def get_all_tiers() -> list[int]:
    """Return available exposure tiers in ascending order."""

    return sorted({algorithm.tier for algorithm in ALL_ALGORITHMS})
