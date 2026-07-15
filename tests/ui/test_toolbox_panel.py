from __future__ import annotations

from PyQt5.QtCore import Qt

from src.ui.toolbox_panel import ToolboxPanel


def _leaf_ids(panel: ToolboxPanel) -> list[str]:
    ids: list[str] = []
    for tier_index in range(panel._tree.topLevelItemCount()):
        tier_item = panel._tree.topLevelItem(tier_index)
        for category_index in range(tier_item.childCount()):
            category_item = tier_item.child(category_index)
            for tool_index in range(category_item.childCount()):
                ids.append(category_item.child(tool_index).data(0, Qt.UserRole))
    return ids


def test_toolbox_is_grouped_by_tier_and_category(qapp) -> None:
    panel = ToolboxPanel()
    assert panel._tree.topLevelItemCount() == 2
    assert panel._tree.topLevelItem(0).data(0, Qt.UserRole) == "__tier__1"
    assert panel._tree.topLevelItem(1).data(0, Qt.UserRole) == "__tier__2"
    ids = _leaf_ids(panel)
    assert "native:buffer" in ids
    assert "native:shortestpathpointtopoint" in ids
    assert len(ids) == len(set(ids))


def test_toolbox_search_matches_algorithm_id(qapp) -> None:
    panel = ToolboxPanel()
    panel._on_search("native:buffer")
    visible_ids: list[str] = []
    for tier_index in range(panel._tree.topLevelItemCount()):
        tier_item = panel._tree.topLevelItem(tier_index)
        for category_index in range(tier_item.childCount()):
            category_item = tier_item.child(category_index)
            for tool_index in range(category_item.childCount()):
                tool_item = category_item.child(tool_index)
                if not tool_item.isHidden():
                    visible_ids.append(tool_item.data(0, Qt.UserRole))
    assert visible_ids == ["native:buffer"]
