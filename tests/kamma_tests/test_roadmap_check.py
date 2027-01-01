"""Tests for the check that the roadmap names every draft and thread."""

import importlib.util
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "kamma/scripts/roadmap_check.py"
spec = importlib.util.spec_from_file_location("roadmap_check", SCRIPT)
assert spec is not None and spec.loader is not None
roadmap_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(roadmap_check)

ROADMAP = """Finished: `kamma/archive/20260101_old/`, 2026-01-01.

| `20260202_open` | a thread |
| draft `kamma/drafts/idea.md` | a draft |
"""


def git(repo: Path, *args: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(["git", *identity, *args], cwd=repo, check=True, capture_output=True)


def write(repo: Path, path: str, text: str = "x\n") -> None:
    file = repo / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init")
    write(tmp_path, "kamma/roadmap.md", ROADMAP)
    write(tmp_path, "kamma/drafts/idea.md")
    write(tmp_path, "kamma/threads/20260202_open/plan.md")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-m", "start")
    return tmp_path


def log_of(repo: Path) -> str:
    log = repo / ".git/roadmap_check.log"
    return log.read_text(encoding="utf-8") if log.exists() else ""


def test_matching_roadmap_passes(repo: Path) -> None:
    assert roadmap_check.find_problems(repo) == []


def test_new_draft_without_a_row_stops(repo: Path) -> None:
    write(repo, "kamma/drafts/new.md")
    git(repo, "add", "kamma/drafts/new.md")
    assert roadmap_check.run_hook(repo) == ["not in the roadmap: kamma/drafts/new.md"]
    assert "stopped | not in the roadmap: kamma/drafts/new.md" in log_of(repo)


def test_archived_thread_with_an_old_row_stops(repo: Path) -> None:
    (repo / "kamma/archive").mkdir()
    git(repo, "mv", "kamma/threads/20260202_open", "kamma/archive/20260202_open")
    assert roadmap_check.run_hook(repo) == [
        "in the roadmap, but gone: kamma/threads/20260202_open"
    ]


def test_deleted_draft_with_its_row_removed_passes_and_is_logged(repo: Path) -> None:
    git(repo, "rm", "kamma/drafts/idea.md")
    write(repo, "kamma/roadmap.md", "| `20260202_open` | a thread |\n")
    git(repo, "add", "kamma/roadmap.md")
    assert roadmap_check.run_hook(repo) == []
    assert log_of(repo).endswith("| ok |\n")


def test_untracked_draft_of_another_session_is_ignored(repo: Path) -> None:
    write(repo, "kamma/drafts/unfinished.md")
    write(repo, "kamma/drafts/idea.md", "changed\n")
    git(repo, "add", "kamma/drafts/idea.md")
    assert roadmap_check.run_hook(repo) == []
    assert log_of(repo) == ""


def test_row_that_is_not_staged_does_not_count(repo: Path) -> None:
    write(repo, "kamma/drafts/new.md")
    git(repo, "add", "kamma/drafts/new.md")
    write(repo, "kamma/roadmap.md", ROADMAP + "`kamma/drafts/new.md`\n")
    assert len(roadmap_check.run_hook(repo)) == 1


def test_old_mismatch_does_not_stop_an_unrelated_commit(repo: Path) -> None:
    write(repo, "kamma/drafts/new.md")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "mismatch")
    write(repo, "code.py")
    git(repo, "add", "code.py")
    assert roadmap_check.run_hook(repo) == []
