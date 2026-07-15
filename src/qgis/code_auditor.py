"""代码审计器 — AST 静态扫描，拦截危险调用。"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field

from src.core.logging import get_logger

logger = get_logger("qgis.code_auditor")

# 禁止的函数/模块调用
_FORBIDDEN_CALLS: frozenset[str] = frozenset({
    "os.system", "os.popen", "subprocess.run", "subprocess.call",
    "subprocess.Popen", "subprocess.check_output", "subprocess.check_call",
    "eval", "exec", "compile", "__import__",
    "importlib.import_module", "importlib.util.spec_from_file_location",
    "ctypes.cdll", "ctypes.windll", "ctypes.CDLL",
    "shutil.rmtree", "shutil.move", "shutil.copy",
    "pathlib.Path.unlink", "pathlib.Path.rmdir",
    "socket.socket", "urllib.request.urlopen",
    "requests.get", "requests.post",
})

# 禁止的模块导入
_FORBIDDEN_MODULES: frozenset[str] = frozenset({
    "ctypes", "socket", "http", "ftplib", "smtplib",
    "xmlrpc", "telnetlib", "paramiko",
})

# 允许的内置函数
_ALLOWED_BUILTINS: frozenset[str] = frozenset({
    "print", "len", "range", "int", "float", "str", "bool",
    "list", "dict", "tuple", "set", "type", "isinstance",
    "enumerate", "zip", "map", "filter", "sorted", "reversed",
    "min", "max", "sum", "abs", "round", "any", "all",
    "True", "False", "None",
})

# 禁止的属性访问（路径相关）
_FORBIDDEN_ATTR_PATHS: frozenset[str] = frozenset({
    "__subclasses__", "__bases__", "__globals__", "__code__",
    "__builtins__", "__import__", "__loader__",
})


@dataclass(frozen=True)
class AuditResult:
    """审计结果。"""
    passed: bool
    violations: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


@dataclass
class CodeAuditor:
    """AST 静态代码审计器。"""

    def audit(self, code: str) -> AuditResult:
        """审计 PyQGIS 代码。"""
        violations: list[str] = []
        warnings: list[str] = []

        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return AuditResult(passed=False, violations=(f"语法错误: {e}",))

        for node in ast.walk(tree):
            self._check_call(node, violations)
            self._check_import(node, violations)
            self._check_attribute(node, violations)
            self._check_string_eval(node, warnings)

        passed = len(violations) == 0
        if not passed:
            logger.warning("代码审计未通过: %d 个违规", len(violations))
            for v in violations:
                logger.warning("  - %s", v)

        return AuditResult(
            passed=passed,
            violations=tuple(violations),
            warnings=tuple(warnings),
        )

    def _check_call(self, node: ast.AST, violations: list[str]) -> None:
        """检查函数调用。"""
        if not isinstance(node, ast.Call):
            return

        call_name = self._get_call_name(node)
        if call_name in _FORBIDDEN_CALLS:
            violations.append(f"禁止调用: {call_name} (行 {node.lineno})")

    def _check_import(self, node: ast.AST, violations: list[str]) -> None:
        """检查导入。"""
        if isinstance(node, ast.Import):
            for alias in node.names:
                module = alias.name.split(".")[0]
                if module in _FORBIDDEN_MODULES:
                    violations.append(f"禁止导入: {alias.name} (行 {node.lineno})")

        elif isinstance(node, ast.ImportFrom):
            if node.module:
                module = node.module.split(".")[0]
                if module in _FORBIDDEN_MODULES:
                    violations.append(f"禁止导入: {node.module} (行 {node.lineno})")

    def _check_attribute(self, node: ast.AST, violations: list[str]) -> None:
        """检查危险属性访问。"""
        if isinstance(node, ast.Attribute):
            if node.attr in _FORBIDDEN_ATTR_PATHS:
                violations.append(f"禁止属性访问: {node.attr} (行 {node.lineno})")

    def _check_string_eval(self, node: ast.AST, warnings: list[str]) -> None:
        """检查字符串中的 eval/exec 调用（间接注入）。"""
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            value = node.value.lower()
            if "eval(" in value or "exec(" in value or "__import__(" in value:
                warnings.append(f"可疑字符串内容 (行 {node.lineno})")

    def _get_call_name(self, node: ast.Call) -> str:
        """提取函数调用的完整名称。"""
        func = node.func
        if isinstance(func, ast.Name):
            return func.id
        if isinstance(func, ast.Attribute):
            parts = []
            current = func
            while isinstance(current, ast.Attribute):
                parts.append(current.attr)
                current = current.value
            if isinstance(current, ast.Name):
                parts.append(current.id)
            return ".".join(reversed(parts))
        return ""
