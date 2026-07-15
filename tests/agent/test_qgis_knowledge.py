from __future__ import annotations

from src.agent.qgis_knowledge import (
    ALGORITHM_MAP,
    ALL_ALGORITHMS,
    TIER1_ALGORITHMS,
    find_algorithm_by_intent,
    get_all_categories,
    get_all_tiers,
)
from src.qgis.algorithms import ALGORITHMS


def test_toolbox_catalog_has_unique_ids_and_matches_tier1_registry() -> None:
    ids = [algorithm.id for algorithm in ALL_ALGORITHMS]
    assert len(ids) == len(set(ids))
    assert set(ALGORITHM_MAP) == set(ids)
    assert {algorithm.id for algorithm in TIER1_ALGORITHMS} == set(ALGORITHMS)


def test_toolbox_catalog_covers_planned_categories_and_tiers() -> None:
    assert get_all_tiers() == [1, 2]
    assert set(get_all_categories()) == {
        "矢量分析",
        "栅格分析",
        "地形分析",
        "空间统计",
        "密度分析",
        "插值分析",
        "水文分析",
        "数据预处理",
        "网络分析",
    }


def test_localized_intent_search_prefers_matching_algorithm() -> None:
    matches = find_algorithm_by_intent("请对道路创建 500 米缓冲区 buffer")
    assert matches
    assert matches[0].id == "native:buffer"
