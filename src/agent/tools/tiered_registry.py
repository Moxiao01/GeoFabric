"""分层工具注册表 — 按 Tier 管理工具的加载与发现。"""

from __future__ import annotations

from langchain_core.tools import StructuredTool

from src.core.logging import get_logger

logger = get_logger("agent.tools.registry")


class TieredToolRegistry:
    """三级工具注册表。

    Tier 1: 始终加载的核心工具（~25 个），约占 1,500 tokens。
    Tier 2: 按意图按需加载的扩展工具（~80 个）。
    Tier 3: 仅管理员可见的专业工具（300+ 个）。
    """

    def __init__(self) -> None:
        self._tier1: list[StructuredTool] = []
        self._tier2: dict[str, list[StructuredTool]] = {}
        self._tier3: list[StructuredTool] = []
        self._loaded = False

    def load_tier1(self) -> None:
        """加载 Tier 1 核心工具。"""
        from src.agent.tools.qgis_tools import get_tier1_tools

        self._tier1 = get_tier1_tools()
        self._loaded = True
        logger.info("Tier 1 工具已加载: %d 个", len(self._tier1))

    def get_agent_tools(self, intent: str = "default") -> list[StructuredTool]:
        """获取当前 Agent 可用的工具列表。

        Args:
            intent: 意图类别，用于决定是否加载 Tier 2 工具。

        Returns:
            当前可用的 StructuredTool 列表。
        """
        if not self._loaded:
            self.load_tier1()

        tools = list(self._tier1)

        # 按意图加载 Tier 2
        tier2_tools = self._discover_tier2(intent)
        tools.extend(tier2_tools)

        logger.debug("Agent 工具集: Tier1=%d + Tier2=%d = %d",
                      len(self._tier1), len(tier2_tools), len(tools))
        return tools

    def get_all_tier3(self) -> list[StructuredTool]:
        """获取 Tier 3 管理员工具（仅管理员调用）。"""
        return list(self._tier3)

    def _discover_tier2(self, intent: str) -> list[StructuredTool]:
        """根据意图发现并加载 Tier 2 工具。"""
        if intent in self._tier2:
            return self._tier2[intent]

        from src.agent.tools.discovery import discover_tier2_tools

        tools = discover_tier2_tools(intent)
        self._tier2[intent] = tools
        logger.info("Tier 2 工具已加载 (intent=%s): %d 个", intent, len(tools))
        return tools

    def register_tier3(self, tools: list[StructuredTool]) -> None:
        """注册 Tier 3 工具。"""
        self._tier3.extend(tools)
        logger.info("Tier 3 工具已注册: %d 个", len(tools))

    @property
    def stats(self) -> dict[str, int]:
        """返回工具统计信息。"""
        return {
            "tier1": len(self._tier1),
            "tier2_cached": sum(len(v) for v in self._tier2.values()),
            "tier3": len(self._tier3),
        }
