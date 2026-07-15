"""意图分类 Prompt — 轻量分类用于 Tier 2 工具按需发现。"""

INTENT_CLASSIFY_PROMPT = """Classify the user's GIS request into ONE category.

Categories:
- vector_buffer: buffer, 缓冲区
- vector_clip: clip, 裁剪
- vector_overlay: intersection, union, difference, 叠加分析
- vector_dissolve: dissolve, 融合
- vector_spatial_join: spatial join, 空间连接
- vector_extract: extract by location, 按位置提取
- raster_terrain: slope, aspect, hillshade, 地形分析
- raster_calc: raster calculator, 栅格计算
- raster_reclassify: reclassify, 重分类
- raster_clip: clip raster, 栅格裁剪
- statistics_zonal: zonal statistics, 分区统计
- statistics_density: density analysis, 密度分析
- statistics_hotspot: hotspot analysis, 热点分析
- data_reproject: reproject, 投影转换
- data_convert: format convert, 格式转换
- data_field_calc: field calculator, 字段计算
- network_shortest_path: shortest path, 最短路径
- network_service_area: service area, 服务区
- multi_step: multi-step analysis, 多步分析

User request: {user_input}

Return ONLY the category name, nothing else."""
