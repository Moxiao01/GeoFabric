"""Right-side Toolbox view organized by the PRD exposure tiers."""

from __future__ import annotations

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.agent.qgis_knowledge import get_algorithms_by_tier, get_all_tiers
from src.core.config import ThemeColors as C

_CATEGORY_ICONS = {
    "矢量分析": "📊",
    "栅格分析": "🗺️",
    "地形分析": "🏔️",
    "空间统计": "📈",
    "密度分析": "🔥",
    "插值分析": "📐",
    "水文分析": "💧",
    "数据预处理": "🔧",
    "网络分析": "🌐",
}

_CATEGORY_NAMES = {
    "矢量分析": "Vector Analysis",
    "栅格分析": "Raster Analysis",
    "地形分析": "Terrain Analysis",
    "空间统计": "Spatial Statistics",
    "密度分析": "Density Analysis",
    "插值分析": "Interpolation",
    "水文分析": "Hydrology",
    "数据预处理": "Data Preprocessing",
    "网络分析": "Network Analysis",
}

_TIER_NAMES = {
    1: "Tier 1 · Core Tools",
    2: "Tier 2 · Extended Tools",
    3: "Tier 3 · Administrator Tools",
}


class ToolboxPanel(QWidget):
    """Searchable Toolbox tree grouped by exposure tier and category."""

    tool_selected = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._category_items: dict[tuple[int, str], QTreeWidgetItem] = {}
        self._setup_ui()
        self._populate_tools()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        search_bar = QWidget()
        search_layout = QHBoxLayout(search_bar)
        search_layout.setContentsMargins(10, 8, 10, 8)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Search tools, categories, or algorithm IDs...")
        self._search.setStyleSheet(f"""
            QLineEdit {{
                background-color: #252530;
                color: {C.TEXT_PRIMARY};
                border: 1px solid {C.BORDER};
                border-radius: 6px;
                padding: 6px 10px;
                font-size: 13px;
            }}
            QLineEdit:focus {{
                border-color: {C.TAB_INACTIVE};
            }}
        """)
        self._search.textChanged.connect(self._on_search)

        clear_btn = QPushButton("×")
        clear_btn.setFixedSize(24, 24)
        clear_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {C.TEXT_SECONDARY};
                border: none;
                font-size: 14px;
            }}
            QPushButton:hover {{ color: {C.TEXT_PRIMARY}; }}
        """)
        clear_btn.clicked.connect(self._clear_search)

        search_layout.addWidget(self._search, 1)
        search_layout.addWidget(clear_btn)
        layout.addWidget(search_bar)

        self._tree = QTreeWidget()
        self._tree.setHeaderHidden(True)
        self._tree.setRootIsDecorated(True)
        self._tree.itemClicked.connect(self._on_item_clicked)
        self._tree.setStyleSheet(f"""
            QTreeWidget {{
                background-color: {C.PANEL_BG};
                border: none;
            }}
            QTreeWidget::item {{
                padding: 4px 6px;
                color: {C.TEXT_PRIMARY};
            }}
            QTreeWidget::item:selected {{
                background-color: {C.SELECTION_BG};
            }}
            QTreeWidget::item:hover {{
                background-color: {C.SELECTION_BG};
            }}
        """)
        layout.addWidget(self._tree, 1)

    @staticmethod
    def _active_registry():
        """Return the active Processing registry, if QGIS is initialized."""

        try:
            from qgis.core import QgsApplication

            if QgsApplication.instance() is not None:
                return QgsApplication.processingRegistry()
        except ImportError:
            pass
        return None

    def _populate_tools(self) -> None:
        """Load catalog entries that exist in the active QGIS runtime."""

        registry = self._active_registry()
        for tier in get_all_tiers():
            algorithms = get_algorithms_by_tier(tier)
            if registry is not None:
                algorithms = [
                    algorithm
                    for algorithm in algorithms
                    if registry.algorithmById(algorithm.id) is not None
                ]
            if not algorithms:
                continue

            tier_item = QTreeWidgetItem()
            tier_item.setText(0, _TIER_NAMES.get(tier, f"Tier {tier}"))
            tier_item.setData(0, Qt.UserRole, f"__tier__{tier}")
            tier_font = tier_item.font(0)
            tier_font.setBold(True)
            tier_font.setPointSize(13)
            tier_item.setFont(0, tier_font)
            self._tree.addTopLevelItem(tier_item)

            categories = list(dict.fromkeys(algorithm.category for algorithm in algorithms))
            for category in categories:
                category_algorithms = [
                    algorithm for algorithm in algorithms if algorithm.category == category
                ]
                icon = _CATEGORY_ICONS.get(category, "📁")
                name = _CATEGORY_NAMES.get(category, category)
                category_item = QTreeWidgetItem(tier_item)
                category_item.setText(0, f"{icon}  {name}")
                category_item.setData(0, Qt.UserRole, f"__category__{tier}:{category}")
                category_item.setToolTip(0, category)
                category_font = category_item.font(0)
                category_font.setBold(True)
                category_item.setFont(0, category_font)
                self._category_items[(tier, category)] = category_item

                for algorithm in category_algorithms:
                    tool_item = QTreeWidgetItem(category_item)
                    tool_item.setText(0, algorithm.name)
                    tool_item.setData(0, Qt.UserRole, algorithm.id)
                    tool_item.setToolTip(
                        0, f"{algorithm.description}\nAlgorithm ID: {algorithm.id}"
                    )

            tier_item.setExpanded(tier == 1)

    def _on_search(self, text: str) -> None:
        """Filter tool leaves and retain only non-empty category/tier branches."""

        keyword = text.strip().lower()
        for tier_index in range(self._tree.topLevelItemCount()):
            tier_item = self._tree.topLevelItem(tier_index)
            tier_visible = False
            for category_index in range(tier_item.childCount()):
                category_item = tier_item.child(category_index)
                category_matches = keyword in (
                    f"{category_item.text(0)} {category_item.toolTip(0)}".lower()
                )
                category_visible = False
                for tool_index in range(category_item.childCount()):
                    tool_item = category_item.child(tool_index)
                    haystack = (
                        f"{tool_item.text(0)} {tool_item.toolTip(0)} "
                        f"{tool_item.data(0, Qt.UserRole)}"
                    ).lower()
                    matches = not keyword or category_matches or keyword in haystack
                    tool_item.setHidden(not matches)
                    category_visible = category_visible or matches
                category_item.setHidden(not category_visible)
                if keyword and category_visible:
                    category_item.setExpanded(True)
                category_visible = category_visible or (
                    not keyword and category_item.childCount() > 0
                )
                tier_visible = tier_visible or category_visible
            tier_item.setHidden(not tier_visible)
            if keyword and tier_visible:
                tier_item.setExpanded(True)

    def _clear_search(self) -> None:
        self._search.clear()

    def _on_item_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        del column
        data = item.data(0, Qt.UserRole)
        if isinstance(data, str) and data and not data.startswith("__"):
            self.tool_selected.emit(data)
