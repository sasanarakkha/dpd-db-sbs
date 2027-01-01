"""Unit tests for archive_check.py"""

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
SCRIPT = REPO_ROOT / "kamma/improve/scripts/archive_check.py"
needs_rg = pytest.mark.skipif(shutil.which("rg") is None, reason="rg is not installed")


def _run_archive_check(file_path: str) -> tuple[dict[str, Any], int]:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), file_path],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        check=False,
    )
    return json.loads(result.stdout), result.returncode


def test_json_shape():
    """Output must include all required keys with correct types."""
    data, exit_code = _run_archive_check("gui2/dps_process_corrections.py")
    assert exit_code == 0
    assert isinstance(data["file"], str)
    assert isinstance(data["docstring"], str)
    assert isinstance(data["size_lines"], int)
    assert isinstance(data["callers"], list)
    assert isinstance(data["in_registry"], bool)
    assert isinstance(data["registry_category"], str)
    assert isinstance(data["has_test"], bool)
    assert isinstance(data["has_entrypoint"], bool)
    assert isinstance(data["imports_from_repo"], list)


def test_missing_file():
    """Non-existent file must return error and exit 1."""
    data, exit_code = _run_archive_check("nonexistent/script.py")
    assert exit_code == 1
    assert "error" in data


def test_real_script_docstring():
    """A known script must return its module docstring."""
    data, _ = _run_archive_check("gui2/dps_process_corrections.py")
    assert "review correction comments" in data["docstring"].lower()


def test_real_script_size():
    """A known script must have a positive line count."""
    data, _ = _run_archive_check("gui2/dps_process_corrections.py")
    assert data["size_lines"] > 0


def test_registry_status_uses_repo_relative_paths():
    """Registry lookup must match repo-relative paths."""
    data, _ = _run_archive_check("gui2/dps_process_corrections.py")
    assert data["in_registry"] is True
    assert data["registry_category"] == "unique_paths"


def test_test_detection_uses_repo_relative_paths():
    """Mirrored tests under tests/ must be detected."""
    data, _ = _run_archive_check("scripts/moving/distribute.py")
    assert data["has_test"] is True


def test_has_entrypoint_true():
    """A script with __main__ guard must report has_entrypoint: true."""
    data, _ = _run_archive_check("gui2/dps_process_corrections.py")
    assert data["has_entrypoint"] is True


def test_no_entrypoint():
    """A module with no __main__ guard must report has_entrypoint: false."""
    data, _ = _run_archive_check("db/models.py")
    assert data["has_entrypoint"] is False


def test_imports_from_repo():
    """imports_from_repo must list local modules."""
    data, _ = _run_archive_check("gui2/dps_process_corrections.py")
    assert "tools" in data["imports_from_repo"]


def test_callers_is_list():
    """callers must always be a list (potentially empty)."""
    data, _ = _run_archive_check("gui2/dps_process_corrections.py")
    assert isinstance(data["callers"], list)


def _module_in(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """Load archive_check.py so that it takes tmp_path for the repo."""
    spec = importlib.util.spec_from_file_location("archive_check", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "REPO_ROOT", tmp_path.resolve())
    monkeypatch.setattr(module, "REGISTRY_PATH", tmp_path / "registry.json")
    return module


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@needs_rg
def test_callers_leave_out_histories_lists_and_drafts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _module_in(tmp_path, monkeypatch)
    script = _write(tmp_path / "scripts/thing.py", "")
    for name in (
        "kamma/archive/a/plan.md",
        "kamma/threads/b/plan.md",
        "kamma/improve/log.md",
        "kamma/improve/ideas.md",
        "kamma/improve/lessons.md",
        "kamma/improve/suggestions/thing.md",
        "kamma/upstream_sync/registry.json",
        "scripts/run.sh",
    ):
        _write(tmp_path / name, "python scripts/thing.py\n")
    assert module._find_callers(script.resolve()) == ["scripts/run.sh"]


@needs_rg
def test_callers_include_other_files_in_kamma(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _module_in(tmp_path, monkeypatch)
    script = _write(tmp_path / "scripts/thing.py", "")
    _write(tmp_path / "kamma/translate/guide.md", "python scripts/thing.py\n")
    assert module._find_callers(script.resolve()) == ["kamma/translate/guide.md"]


@needs_rg
def test_callers_of_a_script_in_kamma() -> None:
    data, _ = _run_archive_check("kamma/translate/scripts/rejects.py")
    assert "kamma/translate/scripts/batch_runner.py" in data["callers"]


@pytest.mark.parametrize(
    "registry",
    [
        {"unique_paths": ["scripts/thing.py"]},
        {"modified_upstream_files": [{"path": "scripts/thing.py"}]},
    ],
)
def test_registry_lists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, registry: dict[str, Any]
) -> None:
    module = _module_in(tmp_path, monkeypatch)
    script = _write(tmp_path / "scripts/thing.py", "")
    _write(tmp_path / "registry.json", json.dumps(registry))
    assert module._check_registry(script.resolve())["in_registry"] is True


def test_registry_keys(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    module = _module_in(tmp_path, monkeypatch)
    script = _write(tmp_path / "scripts/thing.py", "")
    registry = {"sbs_copies": {"scripts/thing.py": {"upstream": "scripts/other.py"}}}
    _write(tmp_path / "registry.json", json.dumps(registry))
    assert module._check_registry(script.resolve()) == {
        "in_registry": True,
        "registry_category": "sbs_copies",
    }


def test_registry_of_a_copy() -> None:
    data, _ = _run_archive_check("exporter/goldendict/export_epd_sbs.py")
    assert data["in_registry"] is True
    assert data["registry_category"] == "inspired_by_upstream"


@pytest.mark.parametrize("folder", ["tests", "tests/scripts/moving", "tests/other"])
def test_test_is_found_in_every_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, folder: str
) -> None:
    module = _module_in(tmp_path, monkeypatch)
    script = tmp_path / "scripts/moving/distribute.sh"
    (tmp_path / folder).mkdir(parents=True)
    (tmp_path / folder / "test_distribute_all.py").touch()
    assert module._check_test(script) is False
    (tmp_path / folder / "test_distribute.py").touch()
    assert module._check_test(script) is True


@needs_rg
def test_callers_when_standard_input_is_an_empty_pipe() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "kamma/translate/scripts/rejects.py"],
        input="",
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        check=True,
    )
    without_pipe, _ = _run_archive_check("kamma/translate/scripts/rejects.py")
    callers = json.loads(result.stdout)["callers"]
    assert "kamma/translate/scripts/batch_runner.py" in callers
    assert callers == without_pipe["callers"]


@pytest.mark.parametrize(
    "error", [FileNotFoundError("rg"), subprocess.TimeoutExpired("rg", 15)]
)
def test_failed_search(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    module = _module_in(tmp_path, monkeypatch)
    script = _write(tmp_path / "scripts/thing.py", "")

    def fail(*args: object, **kwargs: object) -> None:
        raise error

    monkeypatch.setattr(module.subprocess, "run", fail)
    callers = module._find_callers(script.resolve())
    assert len(callers) == 1
    assert callers[0].startswith("UNKNOWN")


def test_incomplete_search(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """rg ends with 2 if it could not read everything, even if it has found something."""
    module = _module_in(tmp_path, monkeypatch)
    script = _write(tmp_path / "scripts/thing.py", "")
    answer = subprocess.CompletedProcess(
        [], 2, stdout="scripts/run.sh\n", stderr="rg: closed: Permission denied\n"
    )
    monkeypatch.setattr(module.subprocess, "run", lambda *args, **kwargs: answer)
    assert module._find_callers(script.resolve()) == [
        "UNKNOWN, the search failed: rg: closed: Permission denied"
    ]
