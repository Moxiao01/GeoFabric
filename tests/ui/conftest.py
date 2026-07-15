"""UI 测试 fixtures。"""

from __future__ import annotations

import sys

import pytest


@pytest.fixture(scope="session")
def qapp():
    """提供 QApplication 实例（PyQt5 测试必需）。"""
    from PyQt5.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app
