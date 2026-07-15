"""Reusable Matplotlib chart widget for analysis result visualization."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt5.QtWidgets import QVBoxLayout, QWidget


class ChartCanvas(FigureCanvasQTAgg):
    """A Qt canvas exposing the chart types required by the product plan."""

    def __init__(self, parent: QWidget | None = None) -> None:
        self.figure = Figure(figsize=(6, 4), tight_layout=True)
        super().__init__(self.figure)
        self.setParent(parent)
        self.axes = self.figure.add_subplot(111)

    def _prepare(self, title: str = "", xlabel: str = "", ylabel: str = "") -> Any:
        self.axes.clear()
        self.axes.set_title(title)
        self.axes.set_xlabel(xlabel)
        self.axes.set_ylabel(ylabel)
        self.axes.grid(False)
        return self.axes

    def _finish(self) -> None:
        self.figure.tight_layout()
        self.draw_idle()

    def draw_bar(
        self, labels: Sequence[Any], values: Sequence[float], *, title: str = "",
        xlabel: str = "", ylabel: str = ""
    ) -> None:
        axes = self._prepare(title, xlabel, ylabel)
        axes.bar([str(label) for label in labels], values)
        self._finish()

    def draw_line(
        self, x: Sequence[float], y: Sequence[float], *, title: str = "",
        xlabel: str = "", ylabel: str = ""
    ) -> None:
        axes = self._prepare(title, xlabel, ylabel)
        axes.plot(x, y, marker="o")
        self._finish()

    def draw_scatter(
        self, x: Sequence[float], y: Sequence[float], *, title: str = "",
        xlabel: str = "", ylabel: str = ""
    ) -> None:
        axes = self._prepare(title, xlabel, ylabel)
        axes.scatter(x, y)
        self._finish()

    def draw_pie(
        self, labels: Sequence[Any], values: Sequence[float], *, title: str = ""
    ) -> None:
        axes = self._prepare(title)
        axes.pie(values, labels=[str(label) for label in labels], autopct="%1.1f%%")
        axes.axis("equal")
        self._finish()

    def draw_histogram(
        self, values: Sequence[float], *, bins: int = 10, title: str = "",
        xlabel: str = "", ylabel: str = "Frequency"
    ) -> None:
        axes = self._prepare(title, xlabel, ylabel)
        axes.hist(values, bins=bins)
        self._finish()

    def clear(self) -> None:
        self.axes.clear()
        self.draw_idle()

    def save_figure(self, path: str, *, dpi: int = 150) -> bool:
        try:
            output = Path(path).expanduser()
            output.parent.mkdir(parents=True, exist_ok=True)
            self.figure.savefig(output, dpi=dpi, bbox_inches="tight")
            return output.is_file()
        except (OSError, ValueError):
            return False


class ChartWidget(QWidget):
    """Container widget that delegates chart operations to :class:`ChartCanvas`."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.canvas = ChartCanvas(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)

    def draw_bar(self, *args: Any, **kwargs: Any) -> None:
        self.canvas.draw_bar(*args, **kwargs)

    def draw_line(self, *args: Any, **kwargs: Any) -> None:
        self.canvas.draw_line(*args, **kwargs)

    def draw_scatter(self, *args: Any, **kwargs: Any) -> None:
        self.canvas.draw_scatter(*args, **kwargs)

    def draw_pie(self, *args: Any, **kwargs: Any) -> None:
        self.canvas.draw_pie(*args, **kwargs)

    def draw_histogram(self, *args: Any, **kwargs: Any) -> None:
        self.canvas.draw_histogram(*args, **kwargs)

    def clear(self) -> None:
        self.canvas.clear()

    def save_figure(self, path: str, *, dpi: int = 150) -> bool:
        return self.canvas.save_figure(path, dpi=dpi)
