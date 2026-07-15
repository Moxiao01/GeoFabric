"""RestrictedPython execution environment for audited generated code.

This is a language-level containment layer, not an operating-system sandbox. It
therefore combines AST auditing, a narrow import allow-list and workspace path
checks; production deployments should still run untrusted work in a separate
process or container.
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from types import ModuleType

from RestrictedPython import compile_restricted, safe_globals
from RestrictedPython.Eval import default_guarded_getiter
from RestrictedPython.Guards import (
    full_write_guard,
    guarded_iter_unpack_sequence,
    guarded_unpack_sequence,
    safer_getattr,
)
from RestrictedPython.PrintCollector import PrintCollector

from src.core.errors import SandboxViolation
from src.core.logging import get_logger
from src.qgis.code_auditor import AuditResult, CodeAuditor

logger = get_logger("qgis.sandbox")

_ALLOWED_IMPORTS = {
    "processing": None,
    "qgis.core": {
        "QgsApplication",
        "QgsCoordinateReferenceSystem",
        "QgsProject",
        "QgsRasterLayer",
        "QgsVectorLayer",
    },
}


@dataclass(frozen=True)
class SandboxResult:
    """Result returned instead of leaking normal execution errors to the UI thread."""

    success: bool
    output: str = ""
    error: str = ""


def _restricted_import(
    name: str,
    globals_: dict[str, object] | None = None,
    locals_: dict[str, object] | None = None,
    fromlist: tuple[str, ...] = (),
    level: int = 0,
) -> ModuleType:
    """Import only QGIS Processing and the approved subset of qgis.core."""
    del globals_, locals_
    if level != 0 or name not in _ALLOWED_IMPORTS:
        raise SandboxViolation(f"Sandbox import denied: {name}")
    allowed_names = _ALLOWED_IMPORTS[name]
    if allowed_names is not None:
        forbidden = {item for item in fromlist if item != "*" and item not in allowed_names}
        if "*" in fromlist or forbidden:
            names = ", ".join(sorted(forbidden or {"*"}))
            raise SandboxViolation(f"Sandbox import denied from {name}: {names}")
    return importlib.import_module(name)


def _create_restricted_globals() -> dict[str, object]:
    """Create RestrictedPython guards without importing QGIS eagerly."""
    restricted = dict(safe_globals)
    builtins = dict(restricted["__builtins__"])
    builtins["__import__"] = _restricted_import
    restricted.update(
        {
            "__builtins__": builtins,
            "_print_": PrintCollector,
            "_getattr_": safer_getattr,
            "_getiter_": default_guarded_getiter,
            "_iter_unpack_sequence_": guarded_iter_unpack_sequence,
            "_unpack_sequence_": guarded_unpack_sequence,
            "_write_": full_write_guard,
        }
    )
    return restricted


def execute_in_sandbox(code: str, audit_result: AuditResult | None = None) -> SandboxResult:
    """Compile, audit and execute generated code in the restricted namespace."""
    # Compile first so malformed source is reported as a normal compilation failure.
    try:
        compiled = compile_restricted(code, "<user_code>", "exec")
    except (SyntaxError, TypeError, ValueError) as exc:
        return SandboxResult(success=False, error=f"编译错误: {exc}")

    audit = audit_result or CodeAuditor().audit(code)
    if not audit.passed:
        violation_msg = "; ".join(audit.violations)
        raise SandboxViolation(f"Code audit failed: {violation_msg}")

    logger.info("Sandbox execution started (code length: %d)", len(code))
    namespace = _create_restricted_globals()
    try:
        exec(compiled, namespace, namespace)
        collector = namespace.get("_print")
        output = collector() if callable(collector) else ""
        logger.info("Sandbox execution succeeded")
        return SandboxResult(success=True, output=str(output))
    except SandboxViolation:
        raise
    except Exception as exc:
        logger.error("Sandbox execution failed: %s", exc)
        return SandboxResult(success=False, error=str(exc))
