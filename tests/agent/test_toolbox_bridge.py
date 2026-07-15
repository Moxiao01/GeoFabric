from __future__ import annotations

from pathlib import Path

from PyQt5.QtCore import QObject, pyqtSignal

from src.agent.toolbox_bridge import ToolboxBridge, _AlgorithmParamDialog


class FakePanel(QObject):
    tool_selected = pyqtSignal(str)


def test_toolbox_signal_contract() -> None:
    assert hasattr(_AlgorithmParamDialog, "outputs_ready")
    assert hasattr(ToolboxBridge, "output_path_ready")
    assert hasattr(ToolboxBridge, "layer_ready")


def test_toolbox_emits_existing_output_file(tmp_path: Path) -> None:
    panel = FakePanel()
    bridge = ToolboxBridge(panel, object())
    output = tmp_path / "result.gpkg"
    output.write_bytes(b"test")
    emitted: list[str] = []
    bridge.output_path_ready.connect(emitted.append)

    bridge._on_outputs_ready({"OUTPUT": str(output)})
    assert emitted == [str(output)]
