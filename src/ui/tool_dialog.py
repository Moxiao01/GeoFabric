"""
通用工具参数对话框。

根据 ParamDef 列表动态生成输入控件，
支持图层选择、数值输入、字段选择等参数类型。
"""

from __future__ import annotations

from typing import Any

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from src.core.config import ThemeColors as C
from src.ui.tool_params import ParamDef

# 兼容旧项目：新项目使用 QGIS QgsProject，没有 geofabric_gis
try:
    import geopandas as gpd
    from geofabric_gis.layer_store import LayerStore, RasterData

    _HAS_GEOFABRIC = True
except ImportError:
    LayerStore = None
    RasterData = None
    gpd = None
    _HAS_GEOFABRIC = False


class ToolDialog(QDialog):
    """通用工具参数对话框。"""

    def __init__(
        self,
        algorithm_id: str,
        tool_name: str,
        params: list[ParamDef],
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._algorithm_id = algorithm_id
        self._params = params
        self._widgets: dict[str, QWidget] = {}
        self._layer_combos: dict[str, QComboBox] = {}

        self.setWindowTitle(tool_name)
        self.setMinimumWidth(400)
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        for param in self._params:
            widget = self._create_widget(param)
            self._widgets[param.name] = widget
            form.addRow(param.label, widget)

        layout.addLayout(form)

        # 按钮
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {C.PANEL_BG};
                color: {C.TEXT_PRIMARY};
            }}
            QLabel {{
                color: {C.TEXT_PRIMARY};
                font-size: 13px;
            }}
            QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox {{
                background-color: #252530;
                color: {C.TEXT_PRIMARY};
                border: 1px solid {C.BORDER};
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 13px;
            }}
            QComboBox:focus, QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
                border-color: {C.TAB_INACTIVE};
            }}
            QPushButton {{
                background-color: {C.SEND_BG};
                color: {C.TEXT_PRIMARY};
                border: 1px solid {C.BUTTON_BORDER};
                border-radius: 4px;
                padding: 6px 16px;
                font-size: 13px;
            }}
            QPushButton:hover {{
                border-color: {C.TITLE_TEXT};
            }}
        """)

    def _create_widget(self, param: ParamDef) -> QWidget:
        """根据参数类型创建对应控件。"""
        if param.type == "layer":
            return self._create_layer_combo(param, layer_type="vector")
        if param.type == "raster_layer":
            return self._create_layer_combo(param, layer_type="raster")
        if param.type == "float":
            return self._create_float_spin(param)
        if param.type == "int":
            return self._create_int_spin(param)
        if param.type == "string":
            return self._create_line_edit(param)
        if param.type == "choice":
            return self._create_choice_combo(param)
        if param.type == "field":
            return self._create_field_combo(param)
        return QLineEdit()

    def _create_layer_combo(self, param: ParamDef, layer_type: str) -> QComboBox:
        """创建图层选择下拉框。"""
        combo = QComboBox()
        # 优先用 QGIS QgsProject，回退到 LayerStore
        try:
            from qgis.core import QgsProject

            project = QgsProject.instance()
            for _layer_id, layer in project.mapLayers().items():
                # 按类型过滤
                from qgis.core import QgsRasterLayer, QgsVectorLayer

                if layer_type == "raster" and not isinstance(layer, QgsRasterLayer):
                    continue
                if layer_type == "vector" and not isinstance(layer, QgsVectorLayer):
                    continue
                combo.addItem(layer.name())
        except ImportError:
            if _HAS_GEOFABRIC and LayerStore is not None:
                store = LayerStore.instance()
                for info in store.list_layers():
                    if layer_type == "raster" and info.layer_type != "栅格":
                        continue
                    if layer_type == "vector" and info.layer_type != "矢量":
                        continue
                    combo.addItem(info.name)

        if param.default and param.default in [combo.itemText(i) for i in range(combo.count())]:
            combo.setCurrentText(param.default)

        if param.help_text:
            combo.setToolTip(param.help_text)

        self._layer_combos[param.name] = combo
        return combo

    def _create_float_spin(self, param: ParamDef) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(-1e9, 1e9)
        spin.setDecimals(6)
        if param.default is not None:
            spin.setValue(float(param.default))
        if param.help_text:
            spin.setToolTip(param.help_text)
        return spin

    def _create_int_spin(self, param: ParamDef) -> QSpinBox:
        spin = QSpinBox()
        spin.setRange(-1000000, 1000000)
        if param.default is not None:
            spin.setValue(int(param.default))
        return spin

    def _create_line_edit(self, param: ParamDef) -> QLineEdit:
        edit = QLineEdit()
        if param.default is not None:
            edit.setText(str(param.default))
        if param.help_text:
            edit.setPlaceholderText(param.help_text)
        return edit

    def _create_choice_combo(self, param: ParamDef) -> QComboBox:
        combo = QComboBox()
        for opt in param.options:
            combo.addItem(opt)
        if param.default and param.default in param.options:
            combo.setCurrentText(param.default)
        return combo

    def _create_field_combo(self, param: ParamDef) -> QComboBox:
        """创建字段选择下拉框，依赖 depends_on 参数选中的图层。"""
        combo = QComboBox()
        combo.setEnabled(False)

        if param.depends_on and param.depends_on in self._layer_combos:
            layer_combo = self._layer_combos[param.depends_on]
            layer_combo.currentTextChanged.connect(
                lambda name: self._update_field_combo(combo, name)
            )
            # 初始化
            if layer_combo.currentText():
                self._update_field_combo(combo, layer_combo.currentText())

        return combo

    def _update_field_combo(self, field_combo: QComboBox, layer_name: str) -> None:
        """根据选中图层更新字段列表。"""
        field_combo.clear()
        if not layer_name:
            field_combo.setEnabled(False)
            return

        fields: list[str] = []
        # 优先用 QGIS
        try:
            from qgis.core import QgsProject, QgsVectorLayer

            project = QgsProject.instance()
            for layer in project.mapLayers().values():
                if layer.name() == layer_name and isinstance(layer, QgsVectorLayer):
                    fields = [field.name() for field in layer.fields()]
                    break
        except ImportError:
            pass

        # 回退到 geofabric_gis
        if not fields and _HAS_GEOFABRIC and LayerStore is not None and gpd is not None:
            store = LayerStore.instance()
            data = store.get_layer(layer_name)
            if data is not None and isinstance(data, gpd.GeoDataFrame):
                fields = [c for c in data.columns if c != "geometry"]

        field_combo.addItems(fields)
        field_combo.setEnabled(bool(fields))

    def _on_accept(self) -> None:
        """验证必填参数后接受对话框。"""
        for param in self._params:
            if not param.required:
                continue
            widget = self._widgets.get(param.name)
            if widget is None:
                continue
            if isinstance(widget, QComboBox) and widget.count() == 0:
                QMessageBox.warning(self, "参数缺失", f"请选择 {param.label}")
                return
            if isinstance(widget, QLineEdit) and not widget.text().strip():
                QMessageBox.warning(self, "参数缺失", f"请填写 {param.label}")
                return
        self.accept()

    def get_values(self) -> dict[str, Any]:
        """获取所有参数的值。"""
        values: dict[str, Any] = {}
        for param in self._params:
            widget = self._widgets.get(param.name)
            if widget is None:
                continue
            if isinstance(widget, QComboBox):
                values[param.name] = widget.currentText()
            elif isinstance(widget, (QDoubleSpinBox, QSpinBox)):
                values[param.name] = widget.value()
            elif isinstance(widget, QLineEdit):
                values[param.name] = widget.text()
        return values
