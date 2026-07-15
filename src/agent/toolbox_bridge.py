"""Bridge the Toolbox tree to QGIS Processing parameter dialogs."""

from __future__ import annotations

import sys
from contextlib import suppress
from pathlib import Path

from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot
from PyQt5.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from src.core.config import QGIS_PREFIX_PATH
from src.qgis.security_policy import sanitize_output_path

_LAYER_PARAMETER_TYPES = {
    "source",
    "vectorSource",
    "raster",
    "mesh",
    "pointCloud",
}
_OUTPUT_PARAMETER_TYPES = {
    "sink",
    "vectorDestination",
    "rasterDestination",
    "fileDestination",
    "folderDestination",
}


class _AlgorithmParamDialog(QDialog):
    """Build a compact form from QGIS Processing parameter definitions."""

    outputs_ready = pyqtSignal(object)

    def __init__(self, algorithm, parent=None) -> None:
        super().__init__(parent)
        self._algorithm = algorithm
        self._widgets: dict[str, tuple[str, object]] = {}
        self._layers: list[object] = []
        self.setWindowTitle(f"Run: {algorithm.displayName()}")
        self.setMinimumWidth(480)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        try:
            from qgis.core import QgsProject
        except ImportError:
            QMessageBox.critical(self, "QGIS unavailable", "QGIS could not be imported.")
            return

        self._layers = list(QgsProject.instance().mapLayers().values())
        for parameter in self._algorithm.parameterDefinitions():
            name = parameter.name()
            description = parameter.description() or name
            parameter_type = parameter.type()
            widget_type, widget = self._create_widget(parameter, parameter_type)
            self._widgets[name] = (widget_type, widget)
            form.addRow(description + ":", widget)

        self._refresh_field_widgets()
        layout.addLayout(form)

        buttons = QHBoxLayout()
        run_button = QPushButton("Run")
        run_button.clicked.connect(self._on_run)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        buttons.addStretch()
        buttons.addWidget(run_button)
        buttons.addWidget(cancel_button)
        layout.addLayout(buttons)

    def _create_widget(self, parameter, parameter_type: str) -> tuple[str, object]:
        default = parameter.defaultValue()

        if parameter_type in _LAYER_PARAMETER_TYPES:
            combo = QComboBox()
            combo.addItem("(not selected)", None)
            for layer in self._layers:
                combo.addItem(layer.name(), layer)
            combo.currentIndexChanged.connect(self._refresh_field_widgets)
            return "layer", combo

        if parameter_type == "field":
            combo = QComboBox()
            combo.setEditable(True)
            return "field", combo

        if parameter_type == "enum":
            combo = QComboBox()
            options = list(parameter.options()) if hasattr(parameter, "options") else []
            combo.addItems([str(option) for option in options])
            allow_multiple = bool(
                parameter.allowMultiple() if hasattr(parameter, "allowMultiple") else False
            )
            if isinstance(default, (list, tuple)) and default:
                default_index = int(default[0])
            elif isinstance(default, int):
                default_index = default
            else:
                default_index = 0
            if combo.count():
                combo.setCurrentIndex(max(0, min(default_index, combo.count() - 1)))
            return ("enum_multi" if allow_multiple else "enum"), combo

        if parameter_type in {"distance", "number", "scale"}:
            spin = QDoubleSpinBox()
            spin.setDecimals(6)
            spin.setRange(-1_000_000_000, 1_000_000_000)
            if default not in (None, ""):
                with suppress(TypeError, ValueError):
                    spin.setValue(float(default))
            return "number", spin

        if parameter_type == "band":
            spin = QSpinBox()
            spin.setRange(1, 999)
            if default not in (None, ""):
                with suppress(TypeError, ValueError):
                    spin.setValue(int(default))
            return "integer", spin

        if parameter_type == "boolean":
            checkbox = QCheckBox()
            checkbox.setChecked(bool(default) if default is not None else False)
            return "bool", checkbox

        if parameter_type in _OUTPUT_PARAMETER_TYPES:
            output = QLineEdit("TEMPORARY_OUTPUT")
            output.setPlaceholderText("TEMPORARY_OUTPUT or a file path")
            return "output", output

        value = QLineEdit()
        if default not in (None, ""):
            value.setText(str(default))
        return "string", value

    def _refresh_field_widgets(self, *_args: object) -> None:
        fields: list[str] = []
        selected_layers = []
        for widget_type, widget in self._widgets.values():
            if widget_type == "layer":
                layer = widget.currentData()
                if layer is not None:
                    selected_layers.append(layer)
        candidate_layers = selected_layers or self._layers
        for layer in candidate_layers:
            try:
                for field in layer.fields():
                    if field.name() not in fields:
                        fields.append(field.name())
            except (AttributeError, TypeError):
                continue
        for widget_type, widget in self._widgets.values():
            if widget_type != "field":
                continue
            current = widget.currentText()
            widget.clear()
            widget.addItems(fields)
            if current:
                widget.setCurrentText(current)

    def _collect_params(self) -> dict[str, object]:
        params: dict[str, object] = {}
        for name, (widget_type, widget) in self._widgets.items():
            if widget_type == "layer":
                params[name] = widget.currentData()
            elif widget_type == "field":
                params[name] = widget.currentText()
            elif widget_type == "number" or widget_type == "integer":
                params[name] = widget.value()
            elif widget_type == "bool":
                params[name] = widget.isChecked()
            elif widget_type == "enum":
                params[name] = widget.currentIndex()
            elif widget_type == "enum_multi":
                params[name] = [widget.currentIndex()]
            elif widget_type == "output":
                value = widget.text().strip() or "TEMPORARY_OUTPUT"
                if value not in {"TEMPORARY_OUTPUT", "memory:"} and not value.startswith("memory:"):
                    value = sanitize_output_path(value)
                params[name] = value
            else:
                params[name] = widget.text()
        return params

    def _on_run(self) -> None:
        import processing

        try:
            result = processing.run(self._algorithm.id(), self._collect_params())
            self.outputs_ready.emit(result)
            QMessageBox.information(
                self, "Completed", f"{self._algorithm.displayName()} completed successfully."
            )
            self.accept()
        except Exception as exc:
            QMessageBox.critical(self, "Processing failed", str(exc))


class ToolboxBridge(QObject):
    """Open Processing dialogs and publish resulting layers to MainWindow."""

    output_path_ready = pyqtSignal(str)
    layer_ready = pyqtSignal(object)

    def __init__(self, toolbox_panel, map_canvas, parent=None) -> None:
        super().__init__(parent)
        self._toolbox = toolbox_panel
        self._canvas = map_canvas
        self._toolbox.tool_selected.connect(self._on_tool_selected)

    @pyqtSlot(object)
    def _on_outputs_ready(self, result: object) -> None:
        if not isinstance(result, dict):
            return
        try:
            from qgis.core import QgsMapLayer
        except ImportError:
            qgs_map_layer_type = None
        else:
            qgs_map_layer_type = QgsMapLayer

        emitted_paths: set[str] = set()
        for value in result.values():
            if qgs_map_layer_type is not None and isinstance(value, qgs_map_layer_type):
                self.layer_ready.emit(value)
                continue
            if not isinstance(value, str):
                continue
            clean_path = value.split("|", 1)[0]
            if Path(clean_path).is_file() and clean_path not in emitted_paths:
                emitted_paths.add(clean_path)
                self.output_path_ready.emit(value)

    @pyqtSlot(str)
    def _on_tool_selected(self, algorithm_id: str) -> None:
        try:
            from qgis.core import QgsApplication

            prefix_path = Path(QGIS_PREFIX_PATH) if QGIS_PREFIX_PATH else Path()
            for candidate in (
                prefix_path / "python" / "plugins",
                prefix_path.parent / "qgis" / "python" / "plugins",
                prefix_path.parent / "qgis-ltr" / "python" / "plugins",
            ):
                candidate_str = str(candidate)
                if candidate.is_dir() and candidate_str not in sys.path:
                    sys.path.insert(0, candidate_str)
                    break

            registry = QgsApplication.processingRegistry()
            algorithm = registry.algorithmById(algorithm_id) if registry is not None else None
            if algorithm is None:
                QMessageBox.warning(
                    self._toolbox,
                    "Algorithm unavailable",
                    f"QGIS Processing did not register: {algorithm_id}",
                )
                return

            parent_widget = self._canvas.canvas if hasattr(self._canvas, "canvas") else self._canvas
            dialog = _AlgorithmParamDialog(algorithm, parent=parent_widget)
            dialog.outputs_ready.connect(self._on_outputs_ready)
            if dialog.exec_() == QDialog.Accepted and hasattr(self._canvas, "refresh"):
                self._canvas.refresh()
        except ImportError as exc:
            QMessageBox.critical(self._toolbox, "QGIS import error", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._toolbox, "Toolbox error", str(exc))
