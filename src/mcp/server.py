"""进程内 MCP Server — 无网络端口，直接 Python 调用。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from src.core.logging import get_logger

logger = get_logger("mcp.server")


@dataclass
class MCPToolInfo:
    """MCP 工具信息。"""
    name: str
    description: str
    input_schema: dict[str, object]


@dataclass
class MCPResourceInfo:
    """MCP 资源信息。"""
    uri: str
    name: str
    mime_type: str


@dataclass
class _RegisteredTool:
    """内部注册条目。"""
    info: MCPToolInfo
    handler: Callable[..., object] | None


class InProcessMCPServer:
    """进程内 MCP Server。"""

    def __init__(self) -> None:
        self._tools: dict[str, _RegisteredTool] = {}
        self._resources: dict[str, MCPResourceInfo] = {}

    def register_tool(
        self,
        info: MCPToolInfo,
        handler: Callable[..., object] | None = None,
    ) -> None:
        self._tools[info.name] = _RegisteredTool(info=info, handler=handler)
        logger.debug("MCP 工具已注册: %s", info.name)

    def list_tools(self) -> list[MCPToolInfo]:
        return [entry.info for entry in self._tools.values()]

    def call_tool(self, name: str, arguments: dict[str, object]) -> object:
        if name not in self._tools:
            raise ValueError(f"工具不存在: {name}")
        entry = self._tools[name]
        logger.info("MCP 调用工具: %s, 参数: %s", name, arguments)
        if entry.handler is None:
            raise ValueError(f"工具 {name} 未绑定 handler")
        try:
            result = entry.handler(**arguments)
            logger.info("MCP 工具完成: %s → %s", name, result)
            return result
        except Exception as e:
            logger.error("MCP 工具执行失败: %s — %s", name, e)
            raise

    def register_resource(self, info: MCPResourceInfo) -> None:
        self._resources[info.uri] = info

    def list_resources(self) -> list[MCPResourceInfo]:
        return list(self._resources.values())
