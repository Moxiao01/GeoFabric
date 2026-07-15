"""Pydantic 输出解析模型 — 统一所有链的输出格式。"""

from __future__ import annotations

from pydantic import BaseModel, Field


class IntentOutput(BaseModel):
    """意图识别链输出。"""

    category: str = Field(
        description="GIS 意图类别，如 vector_buffer, raster_terrain, data_reproject 等"
    )


class OperationOutput(BaseModel):
    """函数映射链输出。"""

    algorithm: str = Field(
        description="QGIS 算法 ID，如 native:buffer, native:clip"
    )
    parameters: dict[str, object] = Field(
        default_factory=dict,
        description="算法参数字典",
    )
    output_format: str = Field(
        default="GPKG",
        description="输出格式: GPKG, GeoTIFF, SHP, GeoJSON, CSV",
    )
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="映射置信度 0.0-1.0",
    )


class CodeOutput(BaseModel):
    """代码生成链输出。"""

    code: str = Field(description="生成的 PyQGIS Python 代码")
    algorithm_used: str = Field(description="使用的 QGIS 算法 ID")
    estimated_memory_mb: int = Field(
        default=0,
        ge=0,
        description="预估内存消耗 (MB)",
    )
