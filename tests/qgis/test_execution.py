"""执行引擎测试 — 验证沙箱和执行器。"""

from __future__ import annotations

import pytest

from src.qgis.sandbox import SandboxResult


class TestSandbox:
    """沙箱执行测试。"""

    def test_basic_print(self) -> None:
        from src.qgis.sandbox import execute_in_sandbox
        code = 'print("hello")'
        result = execute_in_sandbox(code)
        assert result.success
        assert "hello" in result.output

    def test_forbidden_code_blocked(self) -> None:
        from src.qgis.sandbox import execute_in_sandbox
        from src.core.errors import SandboxViolation

        code = 'import os\nos.system("ls")'
        with pytest.raises(SandboxViolation):
            execute_in_sandbox(code)

    def test_syntax_error_returns_failure(self) -> None:
        from src.qgis.sandbox import execute_in_sandbox
        code = "def foo("
        result = execute_in_sandbox(code)
        assert not result.success
        assert "编译错误" in result.error


class TestExecutionState:
    """执行状态机测试。"""

    def test_initial_state(self) -> None:
        from src.qgis.execution_state import ExecutionStatus, ExecutionStateMachine
        sm = ExecutionStateMachine()
        assert sm.status == ExecutionStatus.PENDING

    def test_valid_transition(self) -> None:
        from src.qgis.execution_state import ExecutionStatus, ExecutionStateMachine
        sm = ExecutionStateMachine()
        assert sm.transition(ExecutionStatus.VALIDATING)
        assert sm.status == ExecutionStatus.VALIDATING

    def test_invalid_transition(self) -> None:
        from src.qgis.execution_state import ExecutionStatus, ExecutionStateMachine
        sm = ExecutionStateMachine()
        assert not sm.transition(ExecutionStatus.SUCCESS)
        assert sm.status == ExecutionStatus.PENDING

    def test_full_success_path(self) -> None:
        from src.qgis.execution_state import ExecutionStatus, ExecutionStateMachine
        sm = ExecutionStateMachine()
        assert sm.transition(ExecutionStatus.VALIDATING)
        assert sm.transition(ExecutionStatus.RUNNING)
        assert sm.transition(ExecutionStatus.SUCCESS)
        assert sm.is_terminal

    def test_failure_path(self) -> None:
        from src.qgis.execution_state import ExecutionStatus, ExecutionStateMachine
        sm = ExecutionStateMachine()
        assert sm.transition(ExecutionStatus.VALIDATING)
        assert sm.transition(ExecutionStatus.FAILED)
        assert sm.is_terminal

    def test_history_tracking(self) -> None:
        from src.qgis.execution_state import ExecutionStatus, ExecutionStateMachine
        sm = ExecutionStateMachine()
        sm.transition(ExecutionStatus.VALIDATING)
        sm.transition(ExecutionStatus.RUNNING)
        assert len(sm.history) == 2


class TestFileCleanup:
    """文件清理测试。"""

    def test_cleanup_removes_files(self, tmp_path) -> None:
        from src.qgis.cleanup import FileCleanup
        f = tmp_path / "test.txt"
        f.write_text("test")
        cleanup = FileCleanup()
        cleanup.track_file(f)
        removed = cleanup.cleanup()
        assert removed == 1
        assert not f.exists()

    def test_commit_keeps_files(self, tmp_path) -> None:
        from src.qgis.cleanup import FileCleanup
        f = tmp_path / "test.txt"
        f.write_text("test")
        cleanup = FileCleanup()
        cleanup.track_file(f)
        cleanup.commit()
        assert f.exists()
