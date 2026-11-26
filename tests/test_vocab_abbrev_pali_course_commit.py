"""Tests for commit_generated in vocab_abbrev_pali_course.py, against temporary git repos."""

import subprocess
from pathlib import Path

import pytest

from scripts.export.vocab_abbrev_pali_course import COMMIT_MESSAGE, commit_generated


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
    ).stdout


def make_repo(path: Path) -> Path:
    """A git repo with one commit holding docs/generated/vocab/a.md and other.md."""
    (path / "docs" / "generated" / "vocab").mkdir(parents=True)
    git(path, "init", "-q")
    git(path, "config", "user.email", "test@example.com")
    git(path, "config", "user.name", "test")
    git(path, "config", "commit.gpgsign", "false")
    (path / "docs" / "generated" / "vocab" / "a.md").write_text("a\n")
    (path / "other.md").write_text("x\n")
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", "init")
    return path


def test_commits_only_output_dir_and_leaves_other_staged_work(tmp_path: Path) -> None:
    repo = make_repo(tmp_path / "courses")
    out = repo / "docs" / "generated"
    (repo / "other.md").write_text("x\ny\n")
    git(repo, "add", "other.md")
    (out / "vocab" / "a.md").write_text("a\nchanged\n")
    (out / "vocab" / "new.md").write_text("new\n")

    assert commit_generated(out, dpd_db_root=tmp_path / "dpd-db") == "committed"

    assert git(repo, "log", "-1", "--format=%s").strip() == COMMIT_MESSAGE
    files = git(repo, "show", "--name-only", "--format=", "HEAD").split()
    assert sorted(files) == ["docs/generated/vocab/a.md", "docs/generated/vocab/new.md"]
    assert git(repo, "diff", "--cached", "--name-only").split() == ["other.md"]


def test_no_changes_makes_no_commit(tmp_path: Path) -> None:
    repo = make_repo(tmp_path / "courses")
    before = git(repo, "rev-parse", "HEAD")

    result = commit_generated(repo / "docs" / "generated", dpd_db_root=tmp_path / "x")

    assert result == "no changes"
    assert git(repo, "rev-parse", "HEAD") == before


def test_skips_output_inside_dpd_db(tmp_path: Path) -> None:
    repo = make_repo(tmp_path / "dpd-db")
    out = repo / "docs" / "generated"
    (out / "vocab" / "a.md").write_text("changed\n")
    before = git(repo, "rev-parse", "HEAD")

    assert commit_generated(out, dpd_db_root=repo) == "skipped"
    assert git(repo, "rev-parse", "HEAD") == before


def test_skips_output_outside_any_repo(tmp_path: Path) -> None:
    out = tmp_path / "plain" / "generated"
    out.mkdir(parents=True)

    assert commit_generated(out, dpd_db_root=tmp_path / "x") == "skipped"


def test_failed_commit_tells_to_commit_by_hand(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = make_repo(tmp_path / "courses")
    hook = repo / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    out = repo / "docs" / "generated"
    (out / "vocab" / "a.md").write_text("changed\n")

    assert commit_generated(out, dpd_db_root=tmp_path / "x") == "failed"

    printed = " ".join(capsys.readouterr().out.split())
    assert "NOT committed" in printed
    assert "Please make sure it is committed" in printed
    assert git(repo, "status", "--porcelain").strip() != ""
