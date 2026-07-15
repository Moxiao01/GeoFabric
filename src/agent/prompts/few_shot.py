"""Few-shot 示例集 — 覆盖 6 大 GIS 类别各 3 个示例。"""

from __future__ import annotations

FEW_SHOT_EXAMPLES: list[tuple[str, str]] = [
    # ─── 矢量·缓冲区 ────────────────────────────────────
    (
        "对道路图层做500米缓冲区",
        "Thought: 用户需要对道路图层创建缓冲区，距离500米\n"
        'Action: qgis_buffer\n'
        'Action Input: {"input": "/data/roads.gpkg", "distance": 500}',
    ),
    (
        "创建河流两侧100米的保护区",
        "Thought: 用户需要创建河流缓冲区，距离100米\n"
        'Action: qgis_buffer\n'
        'Action Input: {"input": "/data/rivers.gpkg", "distance": 100}',
    ),
    (
        "在学校周围建立1公里缓冲区并融合",
        "Thought: 用户需要创建学校缓冲区，距离1000米，并融合重叠区域\n"
        'Action: qgis_buffer\n'
        'Action Input: {"input": "/data/schools.gpkg", "distance": 1000, "dissolve": true}',
    ),
    # ─── 矢量·裁剪 ────────────────────────────────────
    (
        "用行政区划裁剪路网数据",
        "Thought: 用户需要用行政区划裁剪路网\n"
        'Action: qgis_clip\n'
        'Action Input: {"input": "/data/roads.gpkg", "overlay": "/data/district.gpkg"}',
    ),
    (
        "用研究区边界裁剪建筑数据",
        "Thought: 用户需要用研究区裁剪建筑\n"
        'Action: qgis_clip\n'
        'Action Input: {"input": "/data/buildings.gpkg", "overlay": "/data/study_area.gpkg"}',
    ),
    (
        "用公园范围裁剪植被数据",
        "Thought: 用户需要用公园范围裁剪植被\n"
        'Action: qgis_clip\n'
        'Action Input: {"input": "/data/vegetation.gpkg", "overlay": "/data/parks.gpkg"}',
    ),
    # ─── 栅格·地形 ────────────────────────────────────
    (
        "计算该DEM数据的坡度",
        "Thought: 用户需要从DEM计算坡度\n"
        'Action: qgis_slope\n'
        'Action Input: {"input": "/data/dem.tif"}',
    ),
    (
        "生成山体阴影图",
        "Thought: 用户需要生成山体阴影\n"
        'Action: qgis_hillshade\n'
        'Action Input: {"input": "/data/dem.tif"}',
    ),
    (
        "计算DEM的坡向",
        "Thought: 用户需要从DEM计算坡向\n"
        'Action: qgis_aspect\n'
        'Action Input: {"input": "/data/dem.tif"}',
    ),
    # ─── 统计·分区 ────────────────────────────────────
    (
        "统计各行政区划内的建筑密度",
        "Thought: 用户需要按行政区划统计建筑密度\n"
        'Action: qgis_zonal_stats\n'
        'Action Input: {"input": "/data/buildings.gpkg", "zones": "/data/districts.gpkg"}',
    ),
    (
        "计算每个乡镇的人口密度",
        "Thought: 用户需要按乡镇统计人口密度\n"
        'Action: qgis_zonal_stats\n'
        'Action Input: {"input": "/data/population.gpkg", "zones": "/data/towns.gpkg"}',
    ),
    (
        "统计各流域内的平均高程",
        "Thought: 用户需要按流域统计平均高程\n"
        'Action: qgis_zonal_stats\n'
        'Action Input: {"input": "/data/dem.tif", "zones": "/data/watersheds.gpkg"}',
    ),
    # ─── 数据·投影 ────────────────────────────────────
    (
        "把坐标系从WGS84转为CGCS2000",
        "Thought: 用户需要将图层从EPSG:4326转为EPSG:4490\n"
        'Action: qgis_reproject\n'
        'Action Input: {"input": "/data/layer.gpkg", "target_crs": "EPSG:4490"}',
    ),
    (
        "将图层重投影到Web墨卡托",
        "Thought: 用户需要将图层转为EPSG:3857\n"
        'Action: qgis_reproject\n'
        'Action Input: {"input": "/data/layer.gpkg", "target_crs": "EPSG:3857"}',
    ),
    (
        "转换坐标系为UTM 50N",
        "Thought: 用户需要将图层转为UTM 50N (EPSG:32650)\n"
        'Action: qgis_reproject\n'
        'Action Input: {"input": "/data/layer.gpkg", "target_crs": "EPSG:32650"}',
    ),
    # ─── 组合·多步 ────────────────────────────────────
    (
        "先用行政区裁剪道路，再做200米缓冲区，最后统计面积",
        "Thought: 这是一个多步分析，先裁剪再缓冲再统计\n"
        'Action: qgis_clip\n'
        'Action Input: {"input": "/data/roads.gpkg", "overlay": "/data/district.gpkg"}\n'
        "\n"
        "Thought: 裁剪完成，接下来做200米缓冲区\n"
        'Action: qgis_buffer\n'
        'Action Input: {"input": "/output/roads_clipped.gpkg", "distance": 200}\n'
        "\n"
        "Thought: 缓冲区完成，最后统计面积\n"
        'Action: qgis_area_calc\n'
        'Action Input: {"input": "/output/buffer_200m.gpkg"}',
    ),
    (
        "对DEM做坡度分析，然后提取坡度大于30度的区域",
        "Thought: 先计算坡度，再按条件提取\n"
        'Action: qgis_slope\n'
        'Action Input: {"input": "/data/dem.tif"}\n'
        "\n"
        "Thought: 坡度计算完成，提取大于30度的区域\n"
        'Action: qgis_raster_calc\n'
        'Action Input: {"input": "/output/slope.tif", "expression": "slope > 30"}',
    ),
    (
        "把建筑数据和用地规划做相交分析，统计各类用地面积",
        "Thought: 先做相交分析，再统计面积\n"
        'Action: qgis_intersection\n'
        'Action Input: {"input": "/data/buildings.gpkg", "overlay": "/data/landuse.gpkg"}\n'
        "\n"
        "Thought: 相交完成，统计各类用地面积\n"
        'Action: qgis_area_calc\n'
        'Action Input: {"input": "/output/intersection.gpkg"}',
    ),
]


def format_few_shot_examples() -> str:
    """将 few-shot 示例格式化为 Prompt 注入文本。"""
    lines: list[str] = []
    for user_input, expected_output in FEW_SHOT_EXAMPLES:
        lines.append(f"User: {user_input}")
        lines.append(expected_output)
        lines.append("")
    return "\n".join(lines)
