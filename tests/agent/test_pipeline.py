"""端到端推理管线测试 — 验证意图识别 → 函数映射 → 代码生成链路。"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.agent.chains.code_gen_chain import generate_code
from src.agent.chains.parsers import CodeOutput, IntentOutput, OperationOutput


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_operation() -> OperationOutput:
    return OperationOutput(
        algorithm="native:buffer",
        parameters={"INPUT": "/data/roads.shp", "DISTANCE": 100, "SEGMENTS": 8, "DISSOLVE": False},
        output_format="gpkg",
        confidence=0.95,
    )


@pytest.fixture
def sample_output_path(tmp_path: Path) -> str:
    return str(tmp_path / "output.gpkg")


# ---------------------------------------------------------------------------
# IntentOutput Tests
# ---------------------------------------------------------------------------

class TestIntentOutput:
    def test_valid_intent(self) -> None:
        intent = IntentOutput(category="vector_buffer")
        assert intent.category == "vector_buffer"

    def test_all_categories(self) -> None:
        categories = [
            "vector_buffer", "vector_overlay", "vector_analysis",
            "raster_terrain", "raster_reclass", "data_reproject",
            "data_convert", "multi_step", "style_symbology",
            "layout_print", "attribute_ops", "spatial_query",
            "network_analysis", "geocode", "file_management",
            "project_management", "metadata", "unknown", "general_chat",
        ]
        for cat in categories:
            intent = IntentOutput(category=cat)
            assert intent.category == cat


# ---------------------------------------------------------------------------
# OperationOutput Tests
# ---------------------------------------------------------------------------

class TestOperationOutput:
    def test_valid_operation(self, sample_operation: OperationOutput) -> None:
        assert sample_operation.algorithm == "native:buffer"
        assert sample_operation.confidence == 0.95

    def test_operation_defaults(self) -> None:
        op = OperationOutput(
            algorithm="native:clip",
            parameters={},
            output_format="gpkg",
            confidence=0.8,
        )
        assert op.output_format == "gpkg"


# ---------------------------------------------------------------------------
# CodeOutput Tests
# ---------------------------------------------------------------------------

class TestCodeOutput:
    def test_valid_code_output(self) -> None:
        output = CodeOutput(
            code='print("hello")',
            algorithm_used="native:buffer",
            estimated_memory_mb=128,
        )
        assert output.code == 'print("hello")'
        assert output.estimated_memory_mb == 128


# ---------------------------------------------------------------------------
# Code Generation Chain Tests
# ---------------------------------------------------------------------------

class TestCodeGenerationChain:
    def test_generates_buffer_code(
        self, sample_operation: OperationOutput, sample_output_path: str
    ) -> None:
        result = generate_code(sample_operation, sample_output_path)
        assert isinstance(result, CodeOutput)
        assert "buffer" in result.code.lower()
        assert result.algorithm_used == "native:buffer"

    def test_generates_clip_code(self, sample_output_path: str) -> None:
        op = OperationOutput(
            algorithm="native:clip",
            parameters={"INPUT": "/data/a.shp", "OVERLAY": "/data/b.shp"},
            output_format="gpkg",
            confidence=0.9,
        )
        result = generate_code(op, sample_output_path)
        assert "clip" in result.code.lower()

    def test_generates_slope_code(self, sample_output_path: str) -> None:
        op = OperationOutput(
            algorithm="native:slope",
            parameters={"INPUT": "/data/dem.tif", "Z_FACTOR": 1.0},
            output_format="tif",
            confidence=0.9,
        )
        result = generate_code(op, sample_output_path)
        assert "slope" in result.code.lower()

    def test_fallback_to_generic_template(self, sample_output_path: str) -> None:
        op = OperationOutput(
            algorithm="unknown:algorithm",
            parameters={"INPUT": "/data/test.shp"},
            output_format="gpkg",
            confidence=0.5,
        )
        result = generate_code(op, sample_output_path)
        assert len(result.code) > 0

    def test_output_path_in_code(self, sample_output_path: str) -> None:
        op = OperationOutput(
            algorithm="native:buffer",
            parameters={"INPUT": "/data/roads.shp", "DISTANCE": 50},
            output_format="gpkg",
            confidence=0.9,
        )
        result = generate_code(op, sample_output_path)
        assert sample_output_path in result.code


# ---------------------------------------------------------------------------
# Registry Tests
# ---------------------------------------------------------------------------

class TestTieredRegistry:
    def test_load_tier1(self) -> None:
        from src.agent.tools.tiered_registry import TieredToolRegistry

        registry = TieredToolRegistry()
        registry.load_tier1()
        assert registry.stats["tier1"] == 27

    def test_get_agent_tools_returns_tier1(self) -> None:
        from src.agent.tools.tiered_registry import TieredToolRegistry

        registry = TieredToolRegistry()
        tools = registry.get_agent_tools("default")
        assert len(tools) >= 25

    def test_stats(self) -> None:
        from src.agent.tools.tiered_registry import TieredToolRegistry

        registry = TieredToolRegistry()
        stats = registry.stats
        assert "tier1" in stats
        assert "tier2_cached" in stats
        assert "tier3" in stats


# ---------------------------------------------------------------------------
# Memory Tests
# ---------------------------------------------------------------------------

class TestMemory:
    def test_create_memory(self) -> None:
        from src.agent.memory import create_memory

        memory = create_memory(k=5)
        assert memory.k == 5
        assert memory.memory_key == "chat_history"

    def test_clear_memory(self) -> None:
        from src.agent.memory import create_memory, clear_memory

        memory = create_memory()
        memory.save_context({"input": "hello"}, {"output": "hi"})
        assert len(memory.chat_memory.messages) > 0
        clear_memory(memory)
        assert len(memory.chat_memory.messages) == 0


# ---------------------------------------------------------------------------
# Callbacks Tests
# ---------------------------------------------------------------------------

class TestQtCallbackHandler:
    def test_handler_creation(self) -> None:
        from src.agent.callbacks import QtCallbackHandler

        handler = QtCallbackHandler()
        assert hasattr(handler, "answer_ready")
        assert hasattr(handler, "error_occurred")
        assert hasattr(handler, "thinking_step")
