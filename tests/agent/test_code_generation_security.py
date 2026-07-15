from __future__ import annotations

import ast
from pathlib import Path

from src.agent.chains.code_gen_chain import generate_code
from src.agent.chains.parsers import OperationOutput


def _operation(algorithm: str, parameters: dict[str, object]) -> OperationOutput:
    return OperationOutput(
        algorithm=algorithm,
        parameters=parameters,
        output_format="gpkg",
        confidence=1.0,
    )


def test_generic_template_uses_real_algorithm_id(tmp_path: Path) -> None:
    code = generate_code(
        _operation("provider:real_algorithm", {"INPUT": "input.gpkg"}),
        str(tmp_path / "output.gpkg"),
    ).code
    assert "processing.run('provider:real_algorithm'" in code
    assert 'parameters[\"OUTPUT\"]' in code


def test_all_templates_assign_output() -> None:
    template_dir = Path("src/agent/templates")
    templates = list(template_dir.glob("*.j2"))
    assert templates
    for template in templates:
        text = template.read_text(encoding="utf-8")
        assert 'parameters["OUTPUT"]' in text, template.name
        assert "GEOFABRIC_OUTPUT=" in text, template.name


def test_quoted_windows_input_cannot_inject_python(tmp_path: Path) -> None:
    hostile = "C:\\data\\x'; __import__('os').system('bad') #.gpkg"
    code = generate_code(
        _operation("native:buffer", {"INPUT": hostile, "DISTANCE": 10}),
        str(tmp_path / "out.gpkg"),
    ).code
    ast.parse(code)
    assert hostile in ast.literal_eval(code.split("parameters = ", 1)[1].splitlines()[0])["INPUT"]
    assert code.count("processing.run(") == 1
