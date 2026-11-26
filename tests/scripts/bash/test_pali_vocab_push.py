"""Tests for pali_vocab_push.sh."""

import os
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
PALI_COURSE_PUSH = REPO_ROOT / "scripts" / "bash" / "pali_vocab_push.sh"

GENERATED_PATHS = "-- docs/generated/vocab docs/generated/abbreviations.md"


def write_fake_git(fake_bin: Path) -> None:
    """Write a fake git executable that records calls and returns controlled output."""
    fake_git = fake_bin / "git"
    fake_git.write_text(
        """#!/bin/sh
printf '%s\\n' "$*" >> "$GIT_LOG"
case "$*" in
  "status --porcelain"*)
    printf '%s' "$GIT_STATUS_OUT"
    ;;
  "log --oneline"*)
    printf '%s' "$GIT_UNPUSHED_OUT"
    ;;
esac
exit 0
""",
    )
    fake_git.chmod(0o755)


def run_course_push(
    tmp_path: Path,
    *,
    status_out: str,
    unpushed_out: str,
) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    """Run the course push helper with fake git and return its command log."""
    home = tmp_path / "home"
    courses_dir = home / "Documents" / "dpd-pali-courses"
    courses_dir.mkdir(parents=True)

    fake_bin = tmp_path / "fake-bin"
    fake_bin.mkdir()
    write_fake_git(fake_bin)

    git_log = tmp_path / "git.log"
    env = {
        **os.environ,
        "HOME": str(home),
        "PATH": f"{fake_bin}:{os.environ['PATH']}",
        "GIT_LOG": str(git_log),
        "GIT_STATUS_OUT": status_out,
        "GIT_UNPUSHED_OUT": unpushed_out,
    }

    result = subprocess.run(
        ["bash", str(PALI_COURSE_PUSH)],
        cwd=tmp_path,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )

    git_commands = git_log.read_text().splitlines() if git_log.exists() else []
    return result, git_commands


def test_pali_course_push_commits_and_pushes_uncommitted_changes(
    tmp_path: Path,
) -> None:
    """Uncommitted generated changes (incl. new files) are committed, then pushed."""
    result, git_commands = run_course_push(
        tmp_path,
        status_out="?? docs/generated/vocab/class-30.md\n",
        unpushed_out="abc123 update pali course vocab\n",
    )

    assert result.returncode == 0, result.stderr
    assert git_commands == [
        f"status --short {GENERATED_PATHS}",
        f"status --porcelain {GENERATED_PATHS}",
        f"add {GENERATED_PATHS}",
        f"commit -m update pali course vocab {GENERATED_PATHS}",
        f"log --oneline @{{u}}..HEAD {GENERATED_PATHS}",
        "push",
    ]


def test_pali_course_push_pushes_commit_made_by_exporter(tmp_path: Path) -> None:
    """A clean tree with an unpushed exporter commit is pushed without a new commit."""
    result, git_commands = run_course_push(
        tmp_path,
        status_out="",
        unpushed_out="def456 docs: refresh DPD vocab exports\n",
    )

    assert result.returncode == 0, result.stderr
    assert git_commands == [
        f"status --short {GENERATED_PATHS}",
        f"status --porcelain {GENERATED_PATHS}",
        f"log --oneline @{{u}}..HEAD {GENERATED_PATHS}",
        "push",
    ]


def test_pali_course_push_skips_clean_course_repo(tmp_path: Path) -> None:
    """A clean course repo with nothing unpushed creates no commit and no push."""
    result, git_commands = run_course_push(
        tmp_path,
        status_out="",
        unpushed_out="",
    )

    assert result.returncode == 0, result.stderr
    assert git_commands == [
        f"status --short {GENERATED_PATHS}",
        f"status --porcelain {GENERATED_PATHS}",
        f"log --oneline @{{u}}..HEAD {GENERATED_PATHS}",
    ]
