from __future__ import annotations

import sys
from types import ModuleType, SimpleNamespace

from langchain_core.agents import AgentAction

from src.agent.prompts.react_output_parser import ReActMultiActionOutputParser
from src.agent.prompts.system_prompt import SYSTEM_PROMPT
from src.agent.tools.qgis_tools import _JsonParsingTool


def test_system_prompt_accepts_chat_history() -> None:
    assert "chat_history" in SYSTEM_PROMPT.input_variables
    assert "{chat_history}" in SYSTEM_PROMPT.template


def test_react_parser_uses_first_action_when_model_outputs_multiple_actions() -> None:
    text = """Thought: 需要先查看图层再查询字段
Action: qgis_list_layers
Action Input: {}
Action: qgis_layer_info
Action Input: {"layer_name": "blocks"}
"""

    result = ReActMultiActionOutputParser().parse(text)

    assert isinstance(result, AgentAction)
    assert result.tool == "qgis_list_layers"
    assert result.tool_input == "{}"


def test_json_parsing_tool_accepts_react_json_string_input() -> None:
    def add_values(left: int, right: int) -> int:
        return left + right

    tool = _JsonParsingTool.from_function(
        func=add_values,
        name="add_values",
        description="Add two integer values",
    )

    assert tool.run('{"left": 2, "right": 3}') == 5


def test_qgis_tool_returns_processing_errors_as_observations(monkeypatch) -> None:
    from src.agent.tools import qgis_tools

    fake_qgis_core = ModuleType("qgis.core")
    fake_qgis_core.QgsApplication = SimpleNamespace(instance=lambda: object())
    monkeypatch.setitem(sys.modules, "qgis", ModuleType("qgis"))
    monkeypatch.setitem(sys.modules, "qgis.core", fake_qgis_core)

    fake_processing = ModuleType("processing")

    def fail_processing_run(algorithm_id: str, params: dict[str, object]) -> object:
        raise RuntimeError("field calculator failed")

    fake_processing.run = fail_processing_run
    monkeypatch.setitem(sys.modules, "processing", fake_processing)
    monkeypatch.setattr(qgis_tools, "_load_vector", lambda path: object())

    tool = next(tool for tool in qgis_tools.get_tier1_tools() if tool.name == "qgis_field_calculator")

    result = tool.run(
        {
            "input_path": "sample.shp",
            "field_name": "rank",
            "expression": "bad expression",
            "field_type": "integer",
            "output_path": "output.gpkg",
        }
    )

    assert "工具执行失败: native:fieldcalculator" in result
    assert "field calculator failed" in result


def test_agent_factory_loads_config_before_reading_provider(monkeypatch) -> None:
    from src.agent import agent_factory

    calls: list[str] = []

    class FakeLlm:
        model_name = "fake-model"

    def fake_get_config() -> object:
        calls.append("config")
        monkeypatch.setenv("GEOFABRIC_LLM_PROVIDER", "mimo")
        return object()

    def fake_create_llm(provider: str) -> FakeLlm:
        calls.append(f"llm:{provider}")
        return FakeLlm()

    monkeypatch.delenv("GEOFABRIC_LLM_PROVIDER", raising=False)
    monkeypatch.setattr(agent_factory, "get_config", fake_get_config)
    monkeypatch.setattr(agent_factory, "_create_llm_from_provider", fake_create_llm)

    agent_factory.AgentFactory()

    assert calls == ["config", "llm:mimo"]
