"""代码生成链 — 算法 → Jinja2 模板 → PyQGIS 代码。"""

from __future__ import annotations

import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, TemplateNotFound

from src.agent.chains.parsers import CodeOutput, OperationOutput
from src.core.logging import get_logger

logger = get_logger("agent.code_gen_chain")

_IS_FROZEN = getattr(sys, "frozen", False)

if _IS_FROZEN:
    # PyInstaller onedir 模式：模板目录打包在 exe 同级目录下
    _TEMPLATE_DIR = Path(sys.executable).resolve().parent / "src" / "agent" / "templates"
else:
    _TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"


def _python_literal(value: object) -> str:
    """Return a safe Python literal while keeping ordinary Windows paths readable."""
    if isinstance(value, str) and "\\" in value:
        has_control_chars = any(ord(char) < 32 for char in value)
        if not has_control_chars and not value.endswith("\\"):
            for quote in ("'", '"'):
                if quote not in value:
                    return f"r{quote}{value}{quote}"
    return repr(value)


def _get_jinja_env() -> Environment:
    """创建 Jinja2 环境。"""
    environment = Environment(
        loader=FileSystemLoader(str(_TEMPLATE_DIR)),
        keep_trailing_newline=True,
        trim_blocks=True,
        lstrip_blocks=True,
        autoescape=False,
    )
    environment.filters["pyrepr"] = _python_literal
    return environment


def _render_template(algorithm: str, params: dict[str, object], output_path: str) -> str:
    """渲染 Jinja2 模板生成 PyQGIS 代码。"""
    env = _get_jinja_env()
    template_name = algorithm.replace(":", "_") + ".j2"

    try:
        template = env.get_template(template_name)
    except TemplateNotFound:
        logger.warning("Template not found: %s, using generic template", template_name)
        template = env.get_template("generic.j2")

    code = template.render(algorithm=algorithm, params=params, output_path=output_path)
    return code.strip()


def generate_code(operation: OperationOutput, output_path: str) -> CodeOutput:
    """从 OperationOutput 生成 PyQGIS 代码。

    Args:
        operation: 函数映射链输出。
        output_path: 输出文件路径。

    Returns:
        CodeOutput 包含生成的代码。
    """
    code = _render_template(
        algorithm=operation.algorithm,
        params=operation.parameters,
        output_path=output_path,
    )

    return CodeOutput(
        code=code,
        algorithm_used=operation.algorithm,
        estimated_memory_mb=0,
    )
