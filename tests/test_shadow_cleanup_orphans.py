"""Unit tests for find_orphans in tests/test_shadow_cleanup.py (orphan selection logic)."""

import subprocess
from pathlib import Path

import pytest

from tests.test_shadow_cleanup import find_orphans, retire_file, run_git


def _registry() -> dict[str, object]:
    return {
        "no_sync_files": ["kamma/"],
        "unique_paths": ["scripts/unique_tool.py"],
        "skip_sync_patterns": ["scripts/archive/", "*.pyc"],
        "russian_copies": {"scripts/a_ru.py": {"upstream": "scripts/a.py"}},
        "sbs_copies": {},
        "dps_copies": {"scripts/dpsdir/": {"upstream": "scripts/dpsorig/"}},
        "tamil_copies": {},
        "inspired_by_upstream": {
            "scripts/inspired.py": {"upstream": "scripts/orig.py"},
            "scripts/inspired_dir/": {"upstream": "scripts/orig_dir/"},
        },
    }


def test_skip_sync_prefix_is_not_orphan() -> None:
    assert find_orphans(["scripts/archive/old.py"], set(), _registry()) == []


def test_skip_sync_glob_is_not_orphan() -> None:
    assert find_orphans(["scripts/x.pyc"], set(), _registry()) == []


def test_inspired_by_upstream_key_is_not_orphan() -> None:
    assert find_orphans(["scripts/inspired.py"], set(), _registry()) == []


def test_file_under_inspired_dir_key_is_not_orphan() -> None:
    assert find_orphans(["scripts/inspired_dir/x.py"], set(), _registry()) == []


def test_shadow_dir_and_unique_are_not_orphans() -> None:
    files = ["scripts/dpsdir/x.py", "scripts/unique_tool.py", "scripts/a_ru.py"]
    assert find_orphans(files, set(), _registry()) == []


def test_unregistered_file_absent_from_upstream_is_orphan() -> None:
    assert find_orphans(["scripts/stray.py"], set(), _registry()) == [
        "scripts/stray.py"
    ]


def test_file_present_in_upstream_is_not_orphan() -> None:
    assert find_orphans(["scripts/up.py"], {"scripts/up.py"}, _registry()) == []


def test_run_git_returns_unquoted_non_ascii_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Non-ASCII tracked paths must come back unquoted so prefix exclusions match."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "scripts" / "archive").mkdir(parents=True)
    (tmp_path / "scripts" / "archive" / "kathā.py").write_text("# x\n")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)

    files = run_git(["ls-files", "--", "scripts/"])

    assert files == ["scripts/archive/kathā.py"]
    assert find_orphans(files, set(), _registry()) == []


def _committed_file(repo: Path, name: str) -> Path:
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    path = repo / name
    path.write_text("old\n", encoding="utf-8")
    subprocess.run(["git", "add", name], cwd=repo, check=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"],
        cwd=repo,
        check=True,
    )
    return path


def test_retire_file_deletes_a_committed_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _committed_file(tmp_path, "stray.py")
    monkeypatch.chdir(tmp_path)

    assert retire_file("stray.py") is True
    assert not path.exists()
    assert run_git(["show", "HEAD:stray.py"]) == ["old"]


def test_retire_file_keeps_a_file_with_uncommitted_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _committed_file(tmp_path, "stray.py")
    path.write_text("new work\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert retire_file("stray.py") is False
    assert path.read_text(encoding="utf-8") == "new work\n"


def test_retire_file_keeps_an_untracked_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _committed_file(tmp_path, "stray.py")
    untracked = tmp_path / "untracked.py"
    untracked.write_text("only copy\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert retire_file("untracked.py") is False
    assert untracked.exists()
