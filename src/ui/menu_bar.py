"""
菜单栏实现。

参考 EX345 的 menuBar() + addMenu() + addAction() 模式，
严格遵循 PRD §5.1.2 定义的菜单结构。
"""

from __future__ import annotations

from PyQt5.QtCore import QObject
from PyQt5.QtWidgets import QApplication, QFileDialog, QMainWindow, QMessageBox


class GeoFabricMenuBar(QObject):
    """GeoFabric 菜单栏。

    菜单结构（PRD §5.1.2）：
    File — 新建会话、打开项目、保存任务历史、导出报告、退出
    Edit — 复制代码、撤销操作、设置
    View — 切换面板显隐、全屏地图、重置布局
    Layer — 图层管理快捷操作
    Processing — 工具箱面板开关、处理历史查看
    Help — 关于、文档链接、问题反馈
    """

    def __init__(self, main_window: QMainWindow):
        super().__init__(main_window)
        self._win = main_window
        self._menubar = main_window.menuBar()
        self._build_file_menu()
        self._build_edit_menu()
        self._build_view_menu()
        self._build_layer_menu()
        self._build_processing_menu()
        self._build_help_menu()

    # ── File ──

    def _build_file_menu(self) -> None:
        menu = self._menubar.addMenu("File")

        action = menu.addAction("New Session")
        action.setShortcut("Ctrl+N")
        action.triggered.connect(self._new_session)

        action = menu.addAction("Open Project...")
        action.setShortcut("Ctrl+O")
        action.triggered.connect(self._open_project)

        action = menu.addAction("Save Task History")
        action.setShortcut("Ctrl+S")
        action.triggered.connect(self._save_history)

        action = menu.addAction("Export Report...")
        action.setShortcut("Ctrl+E")
        action.triggered.connect(self._export_report)

        action = menu.addAction("Export Data...")
        action.setShortcut("Ctrl+Shift+E")
        action.triggered.connect(self._export_data)

        menu.addSeparator()

        action = menu.addAction("Exit")
        action.setShortcut("Alt+F4")
        action.triggered.connect(QApplication.quit)

    # ── Edit ──

    def _build_edit_menu(self) -> None:
        menu = self._menubar.addMenu("Edit")

        action = menu.addAction("Copy Code")
        action.setShortcut("Ctrl+C")
        action.triggered.connect(self._copy_code)

        action = menu.addAction("Undo")
        action.setShortcut("Ctrl+Z")
        action.triggered.connect(self._undo)

        menu.addSeparator()

        action = menu.addAction("Settings...")
        action.setShortcut("Ctrl+,")
        action.triggered.connect(self._show_settings)

    # ── View ──

    def _build_view_menu(self) -> None:
        menu = self._menubar.addMenu("View")

        self._action_layer_mgr = menu.addAction("Layer Manager")
        self._action_layer_mgr.setCheckable(True)
        self._action_layer_mgr.setChecked(True)
        self._action_layer_mgr.triggered.connect(self._toggle_layer_manager)

        self._action_map_canvas = menu.addAction("Map Canvas")
        self._action_map_canvas.setCheckable(True)
        self._action_map_canvas.setChecked(True)
        self._action_map_canvas.triggered.connect(self._toggle_map_canvas)

        menu.addSeparator()

        action = menu.addAction("Full Screen Map")
        action.setShortcut("F11")
        action.triggered.connect(self._toggle_fullscreen)

        action = menu.addAction("Reset Layout")
        action.triggered.connect(self._reset_layout)

    # ── Layer ──

    def _build_layer_menu(self) -> None:
        menu = self._menubar.addMenu("Layer")

        action = menu.addAction("Add Vector...")
        action.triggered.connect(self._add_vector_layer)

        action = menu.addAction("Add Raster...")
        action.triggered.connect(self._add_raster_layer)

        menu.addSeparator()

        action = menu.addAction("Attribute Table")
        action.triggered.connect(self._show_attribute_table)

        action = menu.addAction("Zoom to Layer")
        action.triggered.connect(self._zoom_to_layer)

    # ── Processing ──

    def _build_processing_menu(self) -> None:
        menu = self._menubar.addMenu("Processing")

        action = menu.addAction("Toolbox")
        action.triggered.connect(self._show_toolbox)

        action = menu.addAction("Processing History")
        action.triggered.connect(self._show_processing_history)

    # ── Help ──

    def _build_help_menu(self) -> None:
        menu = self._menubar.addMenu("Help")

        action = menu.addAction("About")
        action.triggered.connect(self._show_about)

        action = menu.addAction("Documentation")
        action.triggered.connect(self._show_documentation)

        action = menu.addAction("Report Issue")
        action.triggered.connect(self._report_issue)

    # ═══════════════════════════════════════════════════
    #  菜单动作实现
    # ═══════════════════════════════════════════════════

    # ── File 动作 ──

    def _new_session(self) -> None:
        if hasattr(self._win, "_new_session"):
            self._win._new_session()

    def _open_project(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self._win,
            "Open Project",
            "",
            "All Supported (*.shp *.geojson *.gpkg *.tif *.tiff);;"
            "Shapefile (*.shp);;GeoJSON (*.geojson);;"
            "GeoPackage (*.gpkg);;GeoTIFF (*.tif *.tiff)",
        )
        if path and hasattr(self._win, "_load_data_file"):
            self._win._load_data_file(path)

    def _save_history(self) -> None:
        if hasattr(self._win, "_save_history"):
            self._win._save_history()

    def _export_report(self) -> None:
        QMessageBox.information(self._win, "Export Report", "Report export feature coming soon.")

    def _export_data(self) -> None:
        """导出当前图层数据。"""
        # 兼容旧项目：新项目使用 QGIS QgsProject
        try:
            import geopandas as gpd
            from export.data_exporter import DataExporter
            from geofabric_gis.layer_store import LayerStore, RasterData
        except ImportError:
            from PyQt5.QtWidgets import QMessageBox

            QMessageBox.information(
                self._win, "Export", "Export feature requires geofabric_gis module."
            )
            return

        store = LayerStore.instance()
        layers = store.list_layers()
        if not layers:
            QMessageBox.warning(self._win, "Export Data", "No layers loaded.")
            return

        # 让用户选择要导出的图层（简单实现：导出第一个图层）
        # TODO: 弹出图层选择对话框
        layer_name = layers[0].name
        data = store.get_layer(layer_name)
        if data is None:
            QMessageBox.warning(self._win, "Export Data", f"Layer '{layer_name}' not found.")
            return

        if isinstance(data, gpd.GeoDataFrame):
            path, _ = QFileDialog.getSaveFileName(
                self._win,
                "Export Vector Data",
                f"{layer_name}.gpkg",
                "GeoPackage (*.gpkg);;Shapefile (*.shp);;GeoJSON (*.geojson);;All Files (*)",
            )
        elif isinstance(data, RasterData):
            path, _ = QFileDialog.getSaveFileName(
                self._win,
                "Export Raster Data",
                f"{layer_name}.tif",
                "GeoTIFF (*.tif);;All Files (*)",
            )
        else:
            QMessageBox.warning(self._win, "Export Data", "Unsupported layer type.")
            return

        if not path:
            return

        driver = DataExporter.guess_driver(path)
        if isinstance(data, gpd.GeoDataFrame):
            success, msg = DataExporter.export_vector(data, path, driver)
        else:
            success, msg = DataExporter.export_raster(data, path)

        if success:
            QMessageBox.information(self._win, "Export Data", msg)
        else:
            QMessageBox.critical(self._win, "Export Failed", msg)

    # ── Edit 动作 ──

    def _copy_code(self) -> None:
        # Code-block selection is not exposed by ChatPanel yet.
        if hasattr(self._win, "_chat_panel"):
            self._win.statusBar().showMessage("Select code text and use Ctrl+C", 3000)

    def _undo(self) -> None:
        pass

    def _show_settings(self) -> None:
        from src.ui.settings_dialog import SettingsDialog

        dlg = SettingsDialog(parent=self._win)
        dlg.exec_()

    # ── View 动作 ──

    def _toggle_layer_manager(self, checked: bool) -> None:
        if hasattr(self._win, "_layer_dock"):
            self._win._layer_dock.setVisible(checked)

    def _toggle_map_canvas(self, checked: bool) -> None:
        if hasattr(self._win, "_map_canvas"):
            self._win._map_canvas.setVisible(checked)

    def _toggle_fullscreen(self) -> None:
        if self._win.isFullScreen():
            self._win.showNormal()
        else:
            self._win.showFullScreen()

    def _reset_layout(self) -> None:
        if hasattr(self._win, "_layer_dock"):
            self._win._layer_dock.setVisible(True)
            self._win._layer_dock.setFloating(False)
        if hasattr(self._win, "_right_dock"):
            self._win._right_dock.setVisible(True)
            self._win._right_dock.setFloating(False)
        if hasattr(self._win, "_map_canvas"):
            self._win._map_canvas.setVisible(True)

    # ── Layer 动作 ──

    def _add_vector_layer(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self._win,
            "Add Vector Layer",
            "",
            "Vector Files (*.shp *.geojson *.gpkg *.kml *.kmz);;All Files (*)",
        )
        if path and hasattr(self._win, "_load_data_file"):
            self._win._load_data_file(path)

    def _add_raster_layer(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self._win,
            "Add Raster Layer",
            "",
            "Raster Files (*.tif *.tiff *.img *.asc);;All Files (*)",
        )
        if path and hasattr(self._win, "_load_data_file"):
            self._win._load_data_file(path)

    def _show_attribute_table(self) -> None:
        QMessageBox.information(self._win, "Attribute Table", "Select a layer first.")

    def _zoom_to_layer(self) -> None:
        if hasattr(self._win, "_map_canvas") and hasattr(self._win._map_canvas, "zoom_full_extent"):
            self._win._map_canvas.zoom_full_extent()

    # ── Processing 动作 ──

    def _show_toolbox(self) -> None:
        if hasattr(self._win, "_right_tabs"):
            self._win._right_tabs.setCurrentIndex(1)  # Toolbox tab

    def _show_processing_history(self) -> None:
        QMessageBox.information(
            self._win, "Processing History", "Processing history feature coming soon."
        )

    # ── Help 动作 ──

    def _show_about(self) -> None:
        QMessageBox.about(
            self._win,
            "About GeoFabric",
            "GeoFabric v0.2.0\n\n"
            "A natural language GIS processing agent.\n"
            "Powered by LangChain + pure Python GIS libraries.",
        )

    def _show_documentation(self) -> None:
        QMessageBox.information(self._win, "Documentation", "Documentation coming soon.")

    def _report_issue(self) -> None:
        QMessageBox.information(self._win, "Report Issue", "Issue reporting coming soon.")
