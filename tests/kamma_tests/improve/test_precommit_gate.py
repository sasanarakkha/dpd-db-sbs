"""Unit tests for precommit_gate.py"""

import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
SCRIPT = REPO_ROOT / "kamma/improve/scripts/precommit_gate.py"


def _run_gate(*args: str) -> tuple[str, int]:
    result = subprocess.run(
        [sys.executable, str(SCRIPT)] + list(args),
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        check=False,
    )
    return (
        result.stdout.strip() + "\n" + result.stderr.strip()
    ).strip(), result.returncode


def test_no_test_flag_fails():
    """Without --test, gate must fail with a clear message."""
    output, exit_code = _run_gate("kamma/improve/scripts/archive_check.py")
    assert exit_code != 0
    assert "--test" in output


def test_missing_file_fails():
    """Non-existent source file must produce FAIL."""
    output, exit_code = _run_gate(
        "nonexistent/file.py",
        "--test",
        "tests/kamma_tests/improve/test_archive_check.py",
    )
    assert exit_code != 0
    assert "not found" in output.lower()


def test_missing_test_file_fails():
    """Non-existent test file must produce FAIL."""
    output, exit_code = _run_gate(
        "kamma/improve/scripts/archive_check.py", "--test", "tests/nonexistent/test.py"
    )
    assert exit_code != 0
    assert "not found" in output.lower()


def test_no_source_files_fails():
    """Zero source files must produce FAIL."""
    output, exit_code = _run_gate()
    assert exit_code != 0
    assert "No source files" in output


def test_missing_test_flag_does_not_run_quality_tools():
    """Missing --test must fail before running ruff/pyright/pyrefly."""
    from kamma.improve.scripts import precommit_gate

    with (
        patch.object(
            sys, "argv", ["precommit_gate.py", "gui2/dps_process_corrections.py"]
        ),
        patch.object(precommit_gate, "_run") as run_tool,
        pytest.raises(SystemExit) as exc_info,
    ):
        precommit_gate.main()

    assert exc_info.value.code == 1
    run_tool.assert_not_called()


def test_pyrefly_command_shows_warnings():
    """Every tool passes, so the gate notes each command and prints PASS."""
    from kamma.improve.scripts import precommit_gate

    argv = [
        "precommit_gate.py",
        "kamma/improve/scripts/precommit_gate.py",
        "--test",
        "tests/kamma_tests/improve/test_precommit_gate.py",
    ]
    with (
        patch.object(sys, "argv", argv),
        patch.object(precommit_gate, "_run", return_value=(0, "", [])) as run_tool,
    ):
        precommit_gate.main()

    commands = [call.args[0] for call in run_tool.call_args_list]
    pyrefly = next(command for command in commands if "pyrefly" in command)
    assert pyrefly[pyrefly.index("--min-severity") + 1] == "warn"
    assert pyrefly[pyrefly.index("--ignore") + 1] == "untyped-import"
    assert pyrefly[-1] == "kamma/improve/scripts/precommit_gate.py"


@pytest.mark.parametrize("fails", [None, "gui2/dps_fields.py", "tools/printer.py"])
def test_pyright_checks_folders_that_its_settings_leave_out(
    fails: str | None, capsys: pytest.CaptureFixture[str]
) -> None:
    """With the project settings, it answers "0 errors" for them without looking."""
    from kamma.improve.scripts import precommit_gate

    commands: list[list[str]] = []

    def run_tool(command: list[str], name: str) -> tuple[int, str, list[str]]:
        commands.append(command)
        output = f"/repo/{fails}\n  /repo/{fails}:3:15 - error: Type is wrong\n1 error"
        return int(name == "pyright" and fails in command), output, []

    test_file = "tests/kamma_tests/improve/test_precommit_gate.py"
    sources = ["gui2/dps_fields.py", "tools/printer.py", test_file]
    with (
        patch.object(sys, "argv", ["precommit_gate.py", *sources, "--test", test_file]),
        patch.object(precommit_gate, "_run", run_tool),
    ):
        if fails:
            with pytest.raises(SystemExit) as exit_info:
                precommit_gate.main()
            assert exit_info.value.code == 1
        else:
            precommit_gate.main()

    pyright = [command[2:] for command in commands if command[2] == "pyright"]
    left_out = ["gui2/dps_fields.py", test_file]
    assert ["pyright", "tools/printer.py"] in pyright
    if fails != "tools/printer.py":
        assert ["pyright", "--project", "/dev/null", *left_out] in pyright
    error = f"FAIL: pyright: /repo/{fails}:3:15 - error: Type is wrong"
    assert capsys.readouterr().out.strip() == (error if fails else "PASS")
