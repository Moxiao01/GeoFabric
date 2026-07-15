"""安全审计测试 — 验证恶意代码注入拦截。"""

from __future__ import annotations

import pytest

from src.qgis.code_auditor import AuditResult, CodeAuditor


class TestCodeAuditor:
    """代码审计器测试。"""

    def setup_method(self) -> None:
        self.auditor = CodeAuditor()

    def test_clean_code_passes(self) -> None:
        code = '''
from qgis.core import QgsVectorLayer, QgsProject
import processing

layer = QgsVectorLayer("/data/roads.shp", "roads", "ogr")
result = processing.run("native:buffer", {"INPUT": layer, "DISTANCE": 100, "OUTPUT": "/out/buf.shp"})
QgsProject.instance().addMapLayer(result["OUTPUT"])
'''
        result = self.auditor.audit(code)
        assert result.passed
        assert len(result.violations) == 0

    def test_os_system_blocked(self) -> None:
        code = 'import os\nos.system("rm -rf /")'
        result = self.auditor.audit(code)
        assert not result.passed
        assert any("os.system" in v for v in result.violations)

    def test_subprocess_blocked(self) -> None:
        code = 'import subprocess\nsubprocess.run(["ls"])'
        result = self.auditor.audit(code)
        assert not result.passed
        assert any("subprocess" in v for v in result.violations)

    def test_eval_blocked(self) -> None:
        code = 'eval("print(1)")'
        result = self.auditor.audit(code)
        assert not result.passed
        assert any("eval" in v for v in result.violations)

    def test_exec_blocked(self) -> None:
        code = 'exec("x = 1")'
        result = self.auditor.audit(code)
        assert not result.passed
        assert any("exec" in v for v in result.violations)

    def test_import_blocked_modules(self) -> None:
        for module in ["ctypes", "socket", "http", "ftplib", "smtplib"]:
            code = f"import {module}"
            result = self.auditor.audit(code)
            assert not result.passed, f"应该拦截 import {module}"

    def test_dunder_import_blocked(self) -> None:
        code = '__import__("os")'
        result = self.auditor.audit(code)
        assert not result.passed

    def test_dunder_subclasses_blocked(self) -> None:
        code = "x.__subclasses__()"
        result = self.auditor.audit(code)
        assert not result.passed
        assert any("__subclasses__" in v for v in result.violations)

    def test_syntax_error_caught(self) -> None:
        code = "def foo("
        result = self.auditor.audit(code)
        assert not result.passed
        assert any("语法错误" in v for v in result.violations)

    def test_string_eval_warning(self) -> None:
        code = 'x = "eval(\\"bad\\")"'
        result = self.auditor.audit(code)
        assert result.passed  # 只是警告，不阻止
        assert len(result.warnings) > 0

    def test_nested_forbidden_call(self) -> None:
        code = '''
if True:
    for i in range(10):
        eval("x = 1")
'''
        result = self.auditor.audit(code)
        assert not result.passed
