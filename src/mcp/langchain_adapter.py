"""MCP -> LangChain Tool 适配器。"""

from __future__ import annotations

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from src.agent.tools.qgis_tools import _JsonParsingTool
from src.mcp.server import InProcessMCPServer, MCPToolInfo
from src.core.logging import get_logger

logger = get_logger("mcp.adapter")


def _create_tool_from_mcp(server: InProcessMCPServer, info: MCPToolInfo) -> StructuredTool:
    """从 MCP 工具信息创建 LangChain StructuredTool。"""

    def _executor(**kwargs: object) -> str:
        result = server.call_tool(info.name, kwargs)
        return str(result)

    fields: dict[str, object] = {}
    annotations: dict[str, type] = {}
    for param_name, param_info in info.input_schema.get("properties", {}).items():
        param_type = param_info.get("type", "string")
        python_type = {"string": str, "number": float, "integer": int, "boolean": bool}.get(param_type, str)
        annotations[param_name] = python_type
        fields[param_name] = Field(description=param_info.get("description", ""))

    schema = type(f"{info.name}Input", (BaseModel,), {"__annotations__": annotations, **fields})

    return _JsonParsingTool.from_function(
        func=_executor,
        name=info.name,
        description=info.description,
        args_schema=schema,
    )


def create_langchain_tools(server: InProcessMCPServer) -> list[StructuredTool]:
    """从 MCP Server 创建 LangChain 工具列表。"""
    tools = []
    for info in server.list_tools():
        try:
            tool = _create_tool_from_mcp(server, info)
            tools.append(tool)
        except Exception as e:
            logger.warning("无法创建工具 %s: %s", info.name, e)
    return tools
