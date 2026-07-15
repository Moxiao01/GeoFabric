from __future__ import annotations

from src.qgis.execution_state import ExecutionStatus
from src.qgis.resource_limiter import ResourceLimits
from src.qgis.sandbox import SandboxResult


def test_execution_worker_success_commits_output(monkeypatch, tmp_path) -> None:
    from src.qgis import executor as executor_module

    output = tmp_path / "created.gpkg"
    output.write_text("keep", encoding="utf-8")
    monkeypatch.setattr(
        executor_module,
        "execute_in_sandbox",
        lambda code: SandboxResult(success=True, output="ok"),
    )
    worker = executor_module.ExecutionWorker(
        "print('ok')",
        limits=ResourceLimits(timeout_seconds=5),
        cleanup_paths=[output],
    )
    results: list[SandboxResult] = []
    worker.result.connect(results.append)

    worker.run()

    assert worker.status == ExecutionStatus.SUCCESS
    assert output.exists()
    assert results and results[0].success
    assert [new for _old, new in worker.state_history] == [
        ExecutionStatus.VALIDATING,
        ExecutionStatus.RUNNING,
        ExecutionStatus.SUCCESS,
    ]


def test_execution_worker_failure_rolls_back_shapefile_family(monkeypatch, tmp_path) -> None:
    from src.qgis import executor as executor_module

    shp = tmp_path / "created.shp"
    shx = tmp_path / "created.shx"
    dbf = tmp_path / "created.dbf"
    for path in (shp, shx, dbf):
        path.write_text("partial", encoding="utf-8")
    monkeypatch.setattr(
        executor_module,
        "execute_in_sandbox",
        lambda code: SandboxResult(success=False, error="boom"),
    )
    worker = executor_module.ExecutionWorker(
        "print('bad')",
        limits=ResourceLimits(timeout_seconds=5),
        cleanup_paths=[shp],
    )
    errors: list[str] = []
    worker.error.connect(errors.append)

    worker.run()

    assert worker.status == ExecutionStatus.FAILED
    assert not shp.exists() and not shx.exists() and not dbf.exists()
    assert errors == ["boom"]


def test_execution_worker_pre_cancelled_never_executes(monkeypatch) -> None:
    from src.qgis import executor as executor_module

    called = False

    def fake_execute(code: str) -> SandboxResult:
        nonlocal called
        called = True
        return SandboxResult(success=True)

    monkeypatch.setattr(executor_module, "execute_in_sandbox", fake_execute)
    worker = executor_module.ExecutionWorker("print('unused')")
    worker.cancel()
    worker.run()

    assert not called
    assert worker.status == ExecutionStatus.CANCELLED
