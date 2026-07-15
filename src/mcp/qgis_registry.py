"""将 25 个 QGIS 工具注册到 MCP Server。"""

from __future__ import annotations

from src.mcp.server import InProcessMCPServer, MCPToolInfo
from src.core.logging import get_logger

logger = get_logger("mcp.qgis_registry")


def register_qgis_tools(server: InProcessMCPServer) -> None:
    """从 qgis_tools.py 提取所有工具并注册到 MCP Server。"""
    from src.agent.tools.qgis_tools import get_tier1_tools

    tools = get_tier1_tools()
    for tool in tools:
        schema = _build_input_schema(tool)
        info = MCPToolInfo(
            name=tool.name,
            description=tool.description,
            input_schema=schema,
        )
        server.register_tool(info, handler=tool.func)
        logger.debug("注册 MCP 工具: %s", tool.name)

    logger.info("已注册 %d 个 QGIS 工具到 MCP Server", len(tools))


def _build_input_schema(tool) -> dict[str, object]:
    """从 StructuredTool 的 args_schema 构建 JSON Schema。"""
    schema_model = tool.args_schema
    if schema_model is None:
        return {"type": "object", "properties": {}, "required": []}

    json_schema = schema_model.model_json_schema()
    properties = json_schema.get("properties", {})
    required = json_schema.get("required", [])

    return {
        "type": "object",
        "properties": properties,
        "required": required,
    }
