"""
GeoFabric 主窗口。

经典三栏式 Dock Widget 布局：
  左侧 — Layer Manager
  中间 — Map Canvas
  右侧 — AI Agent Chat / Toolbox（Tab 切换）
底部状态栏显示坐标系和鼠标坐标。
"""

import json
import math
import os
import tempfile
from pathlib import Path

from PyQt5.QtWidgets import (
    QMainWindow,
    QDockWidget,
    QTabWidget,
    QWidget,
    QVBoxLayout,
    QLabel,
    QStatusBar,
    QFileDialog,
    QDialog,
    QMessageBox,
    QComboBox,
    QDialogButtonBox,
    QFormLayout,
)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QFont, QPixmap

from src.core.config import (
    WINDOW_TITLE,
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    MIN_WINDOW_HEIGHT,
    LAYER_PANEL_WIDTH,
    RIGHT_PANEL_WIDTH,
    LAYER_PANEL_MIN_WIDTH,
    RIGHT_PANEL_MIN_WIDTH,
    ThemeColors as C,
)
from src.ui.toolbar import MainToolBar
from src.ui.layer_panel import LayerPanel
from src.ui.map_canvas import MapCanvas
from src.ui.chat_panel import ChatPanel
from src.ui.toolbox_panel import ToolboxPanel
from src.ui.theme import load_dark_theme
from src.ui.menu_bar import GeoFabricMenuBar
from src.ui.export_dialog import Ui_Form
from src.ui.icons import get_icon
from src.agent.toolbox_bridge import ToolboxBridge


def _parse_scale_denominator(text: str) -> float:
    value = text.strip()
    if ":" in value:
        numerator, denominator = value.split(":", 1)
        if numerator.strip() != "1":
            raise ValueError("scale ratio must start with 1")
        value = denominator.strip()

    scale = float(value)
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("scale denominator must be positive")
    return scale


def _parse_optional_scale_denominator(text: str) -> float | None:
    if not text.strip():
        return None
    return _parse_scale_denominator(text)


def _extract_output_paths(observation: str) -> list[str]:
    """Extract file outputs from a structured QGIS tool observation."""
    try:
        payload = json.loads(observation)
    except (TypeError, json.JSONDecodeError):
        return []
    if not isinstance(payload, dict) or not payload.get("success"):
        return []
    outputs = payload.get("outputs", {})
    if not isinstance(outputs, dict):
        return []
    supported = {".shp", ".geojson", ".gpkg", ".kml", ".tif", ".tiff", ".img", ".asc"}
    paths: list[str] = []
    for value in outputs.values():
        if not isinstance(value, str):
            continue
        clean = value.split("|", 1)[0]
        if Path(clean).suffix.lower() in supported and clean not in paths:
            paths.append(clean)
    return paths


class MainWindow(QMainWindow):
    """GeoFabric 应用主窗口。"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(WINDOW_TITLE)
        self.setWindowIcon(get_icon("app"))
        self.setMinimumSize(QSize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT))
        self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)

        # 应用暗色主题
        self.setStyleSheet(load_dark_theme())

        self._map_tool = None  # 当前地图工具引用
        self._agent_factory = None  # AgentFactory 延迟初始化
        self._history_store = None
        self._history_session_id = None
        self._loaded_output_paths: set[str] = set()
        self._agent_worker = None  # AgentWorker 后台线程
        self.single_renderer = None
        self.categorized_renderer = None
        self.graduated_renderer = None
        self.OutputDialog = Ui_Form()
        self.OutputDialog.pushButton_Preview.clicked.connect(self.OutputPreview)
        self.OutputDialog.pushButton_Export.clicked.connect(self.Button_Export)

        self._setup_toolbar()
        self._setup_panels()
        self._setup_menu_bar()
        self._setup_status_bar()
        self._connect_toolbar_signals()
        self._connect_layer_signals()
        self._connect_chat_signals()

    def _setup_toolbar(self) -> None:
        self._toolbar = MainToolBar(self)
        self.addToolBar(self._toolbar)

    def _setup_panels(self) -> None:
        # ── 左侧：Layer Manager ──
        self._layer_panel = LayerPanel()
        self._layer_dock = QDockWidget("Layer Manager", self)
        self._layer_dock.setWidget(self._layer_panel)
        self._layer_dock.setMinimumWidth(LAYER_PANEL_MIN_WIDTH)
        self._layer_dock.setFeatures(
            QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable
        )
        self.addDockWidget(Qt.LeftDockWidgetArea, self._layer_dock)
        self._layer_dock.resize(LAYER_PANEL_WIDTH, self.height())

        # ── 中间：Map Canvas ──
        self._map_canvas = MapCanvas()
        self.setCentralWidget(self._map_canvas)

        # ── 右侧：Chat / Toolbox Tab 视图 ──
        self._chat_panel = ChatPanel()
        self._toolbox_panel = ToolboxPanel()

        self._right_tabs = QTabWidget()
        self._right_tabs.addTab(self._chat_panel, "AI Agent Chat")
        self._right_tabs.addTab(self._toolbox_panel, "Toolbox")
        self._right_tabs.setTabToolTip(0, "AI Agent Chat")
        self._right_tabs.setTabToolTip(1, "Toolbox")

        # Chat Tab 可关闭（PRD §5.5.0：× 按钮关闭会话但不删除 Tab）
        self._right_tabs.setTabsClosable(True)
        self._right_tabs.tabCloseRequested.connect(self._on_tab_close)
        self._right_tabs.tabBar().setTabButton(
            1, self._right_tabs.tabBar().RightSide, None
        )

        self._right_dock = QDockWidget("AI Agent Chat", self)
        self._right_dock.setWidget(self._right_tabs)
        self._right_dock.setMinimumWidth(RIGHT_PANEL_MIN_WIDTH)
        self._right_dock.setFeatures(
            QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable
        )
        self.addDockWidget(Qt.RightDockWidgetArea, self._right_dock)
        self._right_dock.resize(RIGHT_PANEL_WIDTH, self.height())

        # ── Toolbox Bridge ──
        self._toolbox_bridge = ToolboxBridge(
            toolbox_panel=self._toolbox_panel,
            map_canvas=self._map_canvas,
            parent=self,
        )
        self._toolbox_bridge.output_path_ready.connect(self._load_data_file)
        self._toolbox_bridge.layer_ready.connect(self._register_output_layer)

    def _setup_status_bar(self) -> None:
        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)

        self._crs_label = QLabel("EPSG:4326")
        self._crs_label.setStyleSheet(f"QLabel {{ color: {C.STATUS_TEXT}; }}")

        self._coord_label = QLabel("Coordinates: —")
        self._coord_label.setStyleSheet(f"QLabel {{ color: {C.STATUS_VALUE}; }}")

        self._status_bar.addWidget(self._crs_label)
        self._status_bar.addWidget(QLabel("|"))
        self._status_bar.addWidget(self._coord_label)

        # 连接地图坐标信号
        self._map_canvas.coordinates_changed.connect(self._update_coordinates)

    def _setup_menu_bar(self) -> None:
        """创建菜单栏（PRD §5.1.2）。"""
        self._menu_bar = GeoFabricMenuBar(self)

    def _connect_toolbar_signals(self) -> None:
        """连接工具栏信号到对应槽函数。"""
        tb = self._toolbar
        tb.new_requested.connect(self._new_session)
        tb.open_requested.connect(self._open_project)
        tb.save_requested.connect(self._save_history)
        tb.pan_requested.connect(self._activate_pan)
        tb.zoom_in_requested.connect(self._zoom_in)
        tb.zoom_out_requested.connect(self._zoom_out)
        tb.zoom_full_requested.connect(self._map_canvas.zoom_full_extent)
        tb.identify_requested.connect(self._activate_identify)
        tb.measure_requested.connect(self._activate_measure)
        tb.select_requested.connect(self._activate_select)
        tb.single_symbol_requested.connect(self.Single_Symbol_Renderer)
        tb.categorized_symbol_requested.connect(self.Categorized_Symbol_Renderer)
        tb.graduated_symbol_requested.connect(self.Graduated_Symbol_Renderer)
        tb.export_map_requested.connect(self.Output_Dialog)
        tb.settings_requested.connect(self._show_settings)
        tb.help_requested.connect(self._show_help)

    def _connect_layer_signals(self) -> None:
        """连接图层面板信号到地图操作。"""
        self._layer_panel.visibility_changed.connect(self._set_layer_visibility)
        self._layer_panel.layer_remove_requested.connect(self._remove_project_layer)
        self._layer_panel.render_mode_change_requested.connect(
            self._change_layer_render_mode
        )

    def _update_coordinates(self, x: float, y: float) -> None:
        self._coord_label.setText(f"Coordinates: {x:.2f}, {y:.2f}")

    def _on_tab_close(self, index: int) -> None:
        """Tab 关闭按钮：仅关闭 Chat 会话，不删除 Tab。"""
        if index == 0:
            self._chat_panel.clear_messages()

    # ═══════════════════════════════════════════════════
    #  AI Agent Chat 连接
    # ═══════════════════════════════════════════════════

    def _connect_chat_signals(self) -> None:
        """连接 Chat 面板信号到 Agent 处理逻辑。"""
        self._chat_panel.message_sent.connect(self._on_message_sent)
        self._chat_panel.quick_action_triggered.connect(self._on_message_sent)

    def _get_agent_factory(self):
        """延迟创建 AgentFactory。"""
        if self._agent_factory is None:
            try:
                from src.agent.agent_factory import AgentFactory

                self._agent_factory = AgentFactory()
            except Exception as e:
                from src.core.logging import get_logger

                get_logger("ui.main_window").error("AgentFactory 创建失败: %s", e)
                self._chat_panel.append_log(f"Agent 初始化失败: {e}", "ERROR")
                return None
        return self._agent_factory

    def _on_message_sent(self, text: str) -> None:
        """用户发送消息 → 启动 AgentWorker 后台执行。"""
        # 如果上一个 Worker 还在运行，忽略
        if self._agent_worker is not None and self._agent_worker.isRunning():
            self._chat_panel.append_log("上一个任务仍在执行中...", "WARN")
            return

        factory = self._get_agent_factory()
        if factory is None:
            return

        try:
            executor = factory.create()
        except Exception as e:
            self._chat_panel.append_log(f"Agent 创建失败: {e}", "ERROR")
            return

        from src.agent.agent_worker import AgentWorker

        self._agent_worker = AgentWorker(executor, text, parent=self)

        # 连接 Worker 信号
        self._agent_worker.thinking.connect(self._on_agent_thinking)
        self._agent_worker.progress.connect(self._on_agent_progress)
        self._agent_worker.result.connect(self._on_agent_result)
        self._agent_worker.tool_result.connect(self._on_agent_tool_result)
        self._agent_worker.error.connect(self._on_agent_error)

        self._chat_panel.append_log("正在思考...", "INFO")
        self._record_message("user", text)
        self._agent_worker.start()

    def _on_agent_thinking(self, tool_name: str, tool_input: str) -> None:
        """Agent 调用工具时回调。"""
        self._chat_panel.append_thinking(tool_name, tool_input)

    def _on_agent_progress(self, message: str) -> None:
        """Agent 进度回调。"""
        self._chat_panel.append_log(message, "INFO")

    def _on_agent_tool_result(self, observation: str) -> None:
        """Load tool output layers on the Qt main thread."""
        for path in _extract_output_paths(observation):
            normalized = str(Path(path).resolve())
            if normalized in self._loaded_output_paths or not Path(path).is_file():
                continue
            self._load_data_file(path)
            self._loaded_output_paths.add(normalized)
            self._chat_panel.append_log(f"Loaded output: {path}", "OK")

    def _on_agent_result(self, output: str) -> None:
        self._on_agent_tool_result(output)
        self._chat_panel.append_agent_reply(output)
        self._record_message("agent", output)
        self._agent_worker = None

    def _on_agent_error(self, error_msg: str) -> None:
        self._chat_panel.append_log(error_msg, "ERROR")
        self._chat_panel.append_agent_reply(f"Execution failed: {error_msg}")
        self._record_message("error", error_msg)
        self._agent_worker = None

    # ═══════════════════════════════════════════════════
    #  工具栏槽函数
    # ═══════════════════════════════════════════════════

    def _new_session(self) -> None:
        """Start a new conversation without deleting map layers."""
        self._chat_panel.clear_messages()
        self._history_session_id = None
        if self._agent_factory is not None:
            self._agent_factory.clear_memory()

    def _open_project(self) -> None:
        """打开数据文件。"""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Project",
            "",
            "All Supported (*.shp *.geojson *.gpkg *.tif *.tiff);;"
            "Shapefile (*.shp);;GeoJSON (*.geojson);;"
            "GeoPackage (*.gpkg);;GeoTIFF (*.tif *.tiff)",
        )
        if path:
            self._load_data_file(path)

    def _get_history_store(self):
        if self._history_store is None:
            from src.core.config import get_config
            from src.storage.chat_history import ChatHistoryStore
            self._history_store = ChatHistoryStore(
                get_config().workspace_dir / "chat_history.db"
            )
        return self._history_store

    def _record_message(self, role: str, content: str) -> None:
        try:
            store = self._get_history_store()
            if self._history_session_id is None:
                title = " ".join(content.strip().splitlines())[:40] or "New conversation"
                self._history_session_id = store.create_session(title)
            store.add_message(self._history_session_id, role, content)
        except Exception as exc:
            self._chat_panel.append_log(f"History save failed: {exc}", "WARN")

    def _save_history(self) -> None:
        self._get_history_store()
        QMessageBox.information(
            self, "Save", "Conversation history is saved automatically."
        )

    def _load_data_file(self, path: str) -> None:
        """Load a supported vector or raster file and register it in the UI."""
        from qgis.core import QgsRasterLayer, QgsVectorLayer

        clean_path = path.split("|", 1)[0]
        basename = Path(clean_path).stem
        extension = Path(clean_path).suffix.lower()
        if extension in {".shp", ".geojson", ".gpkg", ".kml", ".kmz"}:
            layer = QgsVectorLayer(path, basename, "ogr")
        elif extension in {".tif", ".tiff", ".img", ".asc"}:
            layer = QgsRasterLayer(path, basename)
        else:
            self._chat_panel.append_log(f"Unsupported output format: {extension}", "WARN")
            return
        if not layer.isValid():
            self._chat_panel.append_log(f"Failed to load output: {path}", "ERROR")
            return
        self._register_output_layer(layer)

    def _register_output_layer(self, layer) -> None:
        """Register a Processing output layer in project, canvas and layer panel."""
        from qgis.core import QgsRasterLayer, QgsWkbTypes

        self._map_canvas.add_layer(layer)
        geometry_type = "polygon"
        if isinstance(layer, QgsRasterLayer):
            geometry_type = "raster"
        elif hasattr(layer, "geometryType"):
            layer_geometry = layer.geometryType()
            if layer_geometry == QgsWkbTypes.PointGeometry:
                geometry_type = "point"
            elif layer_geometry == QgsWkbTypes.LineGeometry:
                geometry_type = "line"
        self._layer_panel.add_layer(
            layer.name(), geometry_type, True, layer.id()
        )

    def _remove_project_layer(self, layer_id: str) -> None:
        """从工程和图层面板移除图层。"""
        from qgis.core import QgsProject

        project = QgsProject.instance()
        if layer_id not in project.mapLayers():
            return

        project.removeMapLayer(layer_id)
        self._layer_panel.remove_layer(layer_id)
        self._sync_canvas_visible_layers()

    def _set_layer_visibility(self, layer_id: str, visible: bool) -> None:
        """切换图层显示状态。"""
        from qgis.core import QgsProject

        root = QgsProject.instance().layerTreeRoot()
        layer_node = root.findLayer(layer_id)
        if layer_node is None:
            return

        layer_node.setItemVisibilityChecked(visible)
        self._sync_canvas_visible_layers()

    def _sync_canvas_visible_layers(self) -> None:
        from qgis.core import QgsProject

        project = QgsProject.instance()
        root = project.layerTreeRoot()
        if self._map_canvas.canvas:
            visible_layers = []
            for layer in project.mapLayers().values():
                node = root.findLayer(layer.id())
                if node is not None and node.itemVisibilityChecked():
                    visible_layers.append(layer)
            self._map_canvas.canvas.setLayers(visible_layers)
        self._map_canvas.refresh()

    def _change_layer_render_mode(self, layer_id: str, mode: str) -> None:
        """切换矢量图层渲染模式。"""
        layer = self._project_layer(layer_id)
        if layer is None:
            return

        if mode == "single":
            self.Single_Symbol_Renderer(layer)
        elif mode == "categorized":
            self.Categorized_Symbol_Renderer(layer)
        elif mode == "graduated":
            self.Graduated_Symbol_Renderer(layer)

    def _project_layer(self, layer_id: str):
        from qgis.core import QgsProject

        layer = QgsProject.instance().mapLayer(layer_id)
        if layer is None or not hasattr(layer, "setRenderer"):
            return None
        return layer

    def _current_vector_layer(self):
        from qgis.core import QgsProject, QgsVectorLayer

        project = QgsProject.instance()
        layer_id = self._layer_panel.current_layer_id()
        if layer_id:
            layer = project.mapLayer(layer_id)
            if isinstance(layer, QgsVectorLayer):
                return layer

        for layer in project.mapLayers().values():
            if isinstance(layer, QgsVectorLayer):
                return layer
        return None

    def _current_map_layer(self):
        from qgis.core import QgsProject

        layer_id = self._layer_panel.current_layer_id()
        if layer_id:
            layer = QgsProject.instance().mapLayer(layer_id)
            if layer is not None:
                return layer

        layers = list(QgsProject.instance().mapLayers().values())
        return layers[0] if layers else None

    def Single_Symbol_Renderer(self, layer=None) -> None:
        from qgis.core import QgsStyle
        from qgis.gui import QgsSingleSymbolRendererWidget

        layer = layer or self._current_vector_layer()
        if layer is None:
            return

        self.single_renderer = QgsSingleSymbolRendererWidget(
            layer,
            QgsStyle.defaultStyle(),
            layer.renderer(),
        )
        self.single_renderer.widgetChanged.connect(self.Single_Symbol_Changed)
        self.single_renderer.show()

    def Single_Symbol_Changed(self) -> None:
        self._apply_renderer_widget(self.single_renderer)

    def Categorized_Symbol_Renderer(self, layer=None) -> None:
        from qgis.core import (
            QgsCategorizedSymbolRenderer,
            QgsRendererCategory,
            QgsSymbol,
        )

        layer = layer or self._current_vector_layer()
        if layer is None:
            return

        fields = layer.fields()
        if len(fields) == 0:
            QMessageBox.warning(self, "分类渲染", "当前图层没有可用于分类渲染的字段。")
            return

        field_name = self._choose_render_field(
            "分类渲染",
            "分类字段",
            [field.name() for field in fields],
        )
        if field_name is None:
            return

        values = list(
            dict.fromkeys(
                feature[field_name]
                for feature in layer.getFeatures()
                if feature[field_name] is not None
            )
        )
        if not values:
            QMessageBox.warning(
                self, "分类渲染", "当前字段没有可用于分类渲染的有效值。"
            )
            return

        categories = [
            QgsRendererCategory(
                value,
                QgsSymbol.defaultSymbol(layer.geometryType()),
                str(value),
            )
            for value in values
        ]
        renderer = QgsCategorizedSymbolRenderer(field_name, categories)

        self._apply_renderer(layer, renderer)

    def Categorized_Symbol_Changed(self) -> None:
        self._apply_renderer_widget(self.categorized_renderer)

    def Graduated_Symbol_Renderer(self, layer=None) -> None:
        from qgis.core import (
            QgsGraduatedSymbolRenderer,
            QgsRendererRange,
            QgsSymbol,
        )

        layer = layer or self._current_vector_layer()
        if layer is None:
            return

        numeric_fields = [field for field in layer.fields() if field.isNumeric()]
        if not numeric_fields:
            QMessageBox.warning(
                self, "分级渲染", "当前图层没有可用于分级渲染的数值字段。"
            )
            return

        field_names = [field.name() for field in numeric_fields]
        field_name = self._choose_render_field(
            "分级渲染",
            "数值字段",
            field_names,
        )
        if field_name is None:
            return

        values = [
            feature[field_name]
            for feature in layer.getFeatures()
            if feature[field_name] is not None
        ]
        if not values:
            QMessageBox.warning(
                self, "分级渲染", "当前字段没有可用于分级渲染的有效数值。"
            )
            return

        minimum = min(values)
        maximum = max(values)
        ranges = [
            QgsRendererRange(
                minimum,
                maximum,
                QgsSymbol.defaultSymbol(layer.geometryType()),
                f"{minimum:g} - {maximum:g}",
            )
        ]
        renderer = QgsGraduatedSymbolRenderer(field_name, ranges)

        self._apply_renderer(layer, renderer)

    def Graduated_Symbol_Changed(self) -> None:
        self._apply_renderer_widget(self.graduated_renderer)

    def _choose_render_field(
        self, title: str, label: str, field_names: list[str]
    ) -> str | None:
        if not field_names:
            return None

        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        layout = QFormLayout(dialog)

        field_combo = QComboBox(dialog)
        field_combo.addItems(field_names)
        layout.addRow(label, field_combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)

        if dialog.exec_() != QDialog.Accepted:
            return None
        return field_combo.currentText()

    def _apply_renderer(self, layer, renderer) -> None:
        if layer is None or renderer is None:
            return

        layer.setRenderer(renderer)
        layer.triggerRepaint()
        self._map_canvas.refresh()

    def _apply_renderer_widget(self, renderer_widget) -> None:
        if renderer_widget is None:
            return

        layer = renderer_widget.layer()
        renderer = renderer_widget.renderer()
        if layer is None or renderer is None:
            return

        layer.setRenderer(renderer.clone())
        layer.triggerRepaint()
        self._map_canvas.refresh()

    def Output_Dialog(self) -> None:
        self.OutputDialog.show()

    def OutputPreview(self) -> None:
        layout = self._build_output_layout()
        if layout is None:
            return

        from qgis.core import QgsLayoutExporter

        exporter = QgsLayoutExporter(layout)
        preview_path = os.path.join(tempfile.gettempdir(), "thematic_map_preview.png")
        if os.path.exists(preview_path):
            try:
                os.remove(preview_path)
            except OSError:
                QMessageBox.warning(self, "专题图预览", "旧预览图被占用，请稍后重试。")
                return

        image = exporter.renderPageToImage(0)
        if not image.save(preview_path, "PNG"):
            QMessageBox.warning(self, "专题图预览", "预览图生成失败。")
            return

        pixmap = QPixmap(preview_path)
        self.OutputDialog.label_Preview.setPixmap(
            pixmap.scaled(
                self.OutputDialog.label_Preview.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )

    def Button_Export(self) -> None:
        output_path = self.OutputDialog.textBrowser_Path.text()
        output_name = self.OutputDialog.textEdit_OutputName.text()
        if not output_path or not output_name:
            QMessageBox.warning(self, "导出专题图", "请选择输出目录并填写输出文件名。")
            return

        layout = self._build_output_layout()
        if layout is None:
            return

        if not output_name.lower().endswith(".pdf"):
            output_name = f"{output_name}.pdf"

        from qgis.core import QgsLayoutExporter

        exporter = QgsLayoutExporter(layout)
        result = exporter.exportToPdf(
            os.path.join(output_path, output_name),
            QgsLayoutExporter.PdfExportSettings(),
        )
        if result != QgsLayoutExporter.Success:
            QMessageBox.warning(
                self, "导出专题图", "PDF 导出失败，请检查输出目录权限。"
            )

    def _build_output_layout(self):
        from qgis.core import (
            QgsLayout,
            QgsLayoutItemLabel,
            QgsLayoutItemLegend,
            QgsLayoutItemMap,
            QgsLayoutItemScaleBar,
            QgsLayoutPoint,
            QgsLayoutSize,
            QgsMapSettings,
            QgsProject,
            QgsRectangle,
            QgsUnitTypes,
        )

        layer = self._current_map_layer()
        if layer is None:
            return None

        try:
            scale = _parse_optional_scale_denominator(
                self.OutputDialog.textEdit_Scale.text()
            )
            map_x = int(self.OutputDialog.textEdit_MapX.text())
            map_y = int(self.OutputDialog.textEdit_MapY.text())
            map_length = int(self.OutputDialog.textEdit_Length.text())
            map_width = int(self.OutputDialog.textEdit_Width.text())
            title_font = int(self.OutputDialog.spinBox_FontSize.text())
            title_x = int(self.OutputDialog.textEdit_TitleX.text())
            title_y = int(self.OutputDialog.textEdit_TitleY.text())
            legend_x = int(self.OutputDialog.textEdit_LegendX.text())
            legend_y = int(self.OutputDialog.textEdit_LegendY.text())
            scale_bar_x = int(self.OutputDialog.textEdit_ScaleBarX.text())
            scale_bar_y = int(self.OutputDialog.textEdit_ScaleBarY.text())
        except ValueError:
            QMessageBox.warning(self, "专题图导出", "请输入有效的数字参数。")
            return None

        title_name = self.OutputDialog.textEdit_TitleName.text()
        legend_name = self.OutputDialog.textEdit_LegendName.text()

        layout = QgsLayout(QgsProject.instance())
        layout.initializeDefaults()

        map_preview = QgsLayoutItemMap(layout)
        map_preview.setRect(20, 20, 20, 20)
        map_settings = QgsMapSettings()
        map_settings.setLayers([layer])
        rect = QgsRectangle(map_settings.fullExtent())
        map_settings.setExtent(rect)
        map_preview.setExtent(rect)
        layout.addLayoutItem(map_preview)
        map_preview.attemptMove(
            QgsLayoutPoint(map_x, map_y, QgsUnitTypes.LayoutMillimeters)
        )
        map_preview.attemptResize(
            QgsLayoutSize(map_length, map_width, QgsUnitTypes.LayoutMillimeters)
        )
        if scale is not None:
            map_preview.setScale(scale)

        title = QgsLayoutItemLabel(layout)
        title.setText(title_name)
        title.setFont(QFont("SimSun", title_font))
        title.adjustSizeToText()
        layout.addLayoutItem(title)
        title.attemptMove(
            QgsLayoutPoint(title_x, title_y, QgsUnitTypes.LayoutMillimeters)
        )

        legend = QgsLayoutItemLegend(layout)
        legend.setTitle(legend_name)
        legend.setLinkedMap(map_preview)
        layout.addLayoutItem(legend)
        legend.attemptMove(
            QgsLayoutPoint(legend_x, legend_y, QgsUnitTypes.LayoutMillimeters)
        )

        scale_bar = QgsLayoutItemScaleBar(layout)
        scale_bar.setStyle("Single Box")
        scale_bar.setLinkedMap(map_preview)
        scale_bar.applyDefaultSize()
        layout.addLayoutItem(scale_bar)
        scale_bar.attemptMove(
            QgsLayoutPoint(scale_bar_x, scale_bar_y, QgsUnitTypes.LayoutMillimeters)
        )

        return layout

    # ── 地图工具 ──

    def _activate_pan(self) -> None:
        from qgis.gui import QgsMapToolPan

        canvas = self._map_canvas.canvas
        if canvas:
            self._map_tool = QgsMapToolPan(canvas)
            canvas.setMapTool(self._map_tool)

    def _zoom_in(self) -> None:
        from qgis.gui import QgsMapToolZoom

        canvas = self._map_canvas.canvas
        if canvas:
            self._map_tool = QgsMapToolZoom(canvas, False)
            canvas.setMapTool(self._map_tool)

    def _zoom_out(self) -> None:
        from qgis.gui import QgsMapToolZoom

        canvas = self._map_canvas.canvas
        if canvas:
            self._map_tool = QgsMapToolZoom(canvas, True)
            canvas.setMapTool(self._map_tool)

    def _activate_identify(self) -> None:
        from qgis.gui import QgsMapToolIdentify

        canvas = self._map_canvas.canvas
        if canvas:
            self._map_tool = QgsMapToolIdentify(canvas)
            canvas.setMapTool(self._map_tool)

    def _activate_measure(self) -> None:
        canvas = self._map_canvas.canvas
        if canvas is None:
            return
        try:
            from qgis.gui import QgsMapToolMeasureDistance
            self._map_tool = QgsMapToolMeasureDistance(canvas)
            canvas.setMapTool(self._map_tool)
        except (ImportError, TypeError) as exc:
            self._chat_panel.append_log(f"Measure tool unavailable: {exc}", "WARN")

    def _activate_select(self) -> None:
        canvas = self._map_canvas.canvas
        if canvas is None:
            return
        try:
            from qgis.core import QgsVectorLayer
            from qgis.gui import QgsMapToolIdentifyFeature
            layer = canvas.currentLayer()
            if not isinstance(layer, QgsVectorLayer):
                self._chat_panel.append_log("Select a vector layer first.", "WARN")
                return
            self._map_tool = QgsMapToolIdentifyFeature(canvas, layer)
            self._map_tool.featureIdentified.connect(
                lambda feature: layer.selectByIds([feature.id()])
            )
            canvas.setMapTool(self._map_tool)
        except (ImportError, TypeError) as exc:
            self._chat_panel.append_log(f"Selection tool unavailable: {exc}", "WARN")

    def _show_settings(self) -> None:
        """打开设置对话框。"""
        from src.ui.settings_dialog import SettingsDialog

        dlg = SettingsDialog(parent=self)
        if dlg.exec_() == QDialog.Accepted:
            # 设置保存后重置 AgentFactory，使新配置生效
            self._agent_factory = None
            from src.core.logging import get_logger

            get_logger("ui.main_window").info("AgentFactory 已重置，新 LLM 配置将生效")

    def _show_help(self) -> None:
        from PyQt5.QtWidgets import QMessageBox

        QMessageBox.about(
            self,
            "About GeoFabric",
            "GeoFabric v0.2.0\n\nA natural language GIS processing agent.",
        )

    # ── 公开属性 ──

    @property
    def layer_panel(self) -> LayerPanel:
        return self._layer_panel

    @property
    def map_canvas(self) -> MapCanvas:
        return self._map_canvas

    @property
    def chat_panel(self) -> ChatPanel:
        return self._chat_panel

    @property
    def toolbox_panel(self) -> ToolboxPanel:
        return self._toolbox_panel

    def closeEvent(self, event) -> None:
        if self._history_store is not None:
            self._history_store.close()
            self._history_store = None
        super().closeEvent(event)

    @property
    def toolbar(self) -> MainToolBar:
        return self._toolbar
