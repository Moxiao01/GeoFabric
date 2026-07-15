"""ChartWidget 单元测试。"""

from __future__ import annotations

import pytest

from src.ui.chart_widget import ChartCanvas, ChartWidget


def test_chart_widget_creation(qapp) -> None:
    widget = ChartWidget()
    assert widget.canvas is not None


def test_chart_canvas_creation(qapp) -> None:
    canvas = ChartCanvas()
    assert canvas is not None


def test_draw_bar(qapp) -> None:
    widget = ChartWidget()
    widget.draw_bar(["A", "B", "C"], [10, 20, 30], title="柱状图")


def test_draw_line(qapp) -> None:
    widget = ChartWidget()
    widget.draw_line([1, 2, 3, 4], [10, 15, 13, 18], title="折线图")


def test_draw_scatter(qapp) -> None:
    widget = ChartWidget()
    widget.draw_scatter([1, 2, 3], [4, 5, 6], title="散点图")


def test_draw_pie(qapp) -> None:
    widget = ChartWidget()
    widget.draw_pie(["A", "B", "C"], [30, 40, 30], title="饼图")


def test_draw_histogram(qapp) -> None:
    widget = ChartWidget()
    data = [1, 2, 2, 3, 3, 3, 4, 4, 5]
    widget.draw_histogram(data, bins=5, title="直方图")


def test_save_figure(qapp, tmp_path) -> None:
    canvas = ChartCanvas()
    canvas.draw_bar(["X", "Y"], [1, 2])
    out = str(tmp_path / "chart.png")
    assert canvas.save_figure(out) is True


def test_clear(qapp) -> None:
    canvas = ChartCanvas()
    canvas.draw_bar(["A", "B"], [1, 2])
    canvas.clear()
