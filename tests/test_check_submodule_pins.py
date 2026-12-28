"""Verify the submodule pin checker reports pins that a fresh checkout could not fetch."""

import os
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from kamma.upstream_sync.scripts import check_submodule_pins as checker

OUR_PIN = "a" * 40
UPSTREAM_PIN = "b" * 40
SUBMODULE = "resources/dict"
GhReply = tuple[int, str]


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t.t", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def _pin(repo: Path, sha: str, path: str) -> None:
    _git(repo, "update-index", "--add", "--cacheinfo", f"160000,{sha},{path}")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repo whose HEAD plays upstream, with our own pin staged but not committed."""
    for name in list(os.environ):
        if name.startswith("GIT_"):
            monkeypatch.delenv(name)
    _git(tmp_path, "init", "-q")
    (tmp_path / ".gitmodules").write_text(
        f'[submodule "{SUBMODULE}"]\n'
        f"\tpath = {SUBMODULE}\n"
        "\turl = https://github.com/owner/dict.git\n",
        encoding="utf-8",
    )
    _git(tmp_path, "add", ".gitmodules")
    _pin(tmp_path, UPSTREAM_PIN, SUBMODULE)
    _git(tmp_path, "commit", "-q", "-m", "upstream")
    _pin(tmp_path, OUR_PIN, SUBMODULE)
    return tmp_path


@pytest.fixture
def fake_gh(
    monkeypatch: pytest.MonkeyPatch,
) -> Callable[[GhReply], list[tuple[str, str]]]:
    """Replace the GitHub call with a fixed reply and record what was looked up."""

    def install(reply: GhReply) -> list[tuple[str, str]]:
        calls: list[tuple[str, str]] = []

        def fake(repo: str, sha: str) -> subprocess.CompletedProcess[str]:
            calls.append((repo, sha))
            return subprocess.CompletedProcess([], reply[0], stdout="", stderr=reply[1])

        monkeypatch.setattr(checker, "run_gh_lookup", fake)
        return calls

    return install


def test_pin_missing_on_github_is_reported(
    repo: Path, fake_gh: Callable, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh((1, "gh: No commit found for SHA: aaaa (HTTP 422)"))

    assert checker.check_submodule_pins(_git(repo, "rev-parse", "HEAD"), repo) == 1

    output = capsys.readouterr().out
    assert f"missing on GitHub: {SUBMODULE}" in output
    assert "could not check" not in output


def test_upstream_submodule_without_our_pointer_is_reported(
    repo: Path, fake_gh: Callable, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh((0, ""))
    _git(repo, "rm", "-q", "--cached", SUBMODULE)

    assert checker.check_submodule_pins(_git(repo, "rev-parse", "HEAD"), repo) == 1

    assert f"no pointer in our index: {SUBMODULE}" in capsys.readouterr().out


@pytest.mark.parametrize(
    "stderr",
    ["error connecting to api.github.com", "gh: Not Found (HTTP 404)"],
)
def test_failed_lookup_is_not_taken_for_an_answer(
    repo: Path,
    fake_gh: Callable,
    capsys: pytest.CaptureFixture[str],
    stderr: str,
) -> None:
    fake_gh((1, stderr))

    assert checker.check_submodule_pins(_git(repo, "rev-parse", "HEAD"), repo) == 1

    output = capsys.readouterr().out
    assert f"could not check: {SUBMODULE}" in output
    assert "missing on GitHub" not in output


def test_existing_pin_that_differs_from_upstream_passes(
    repo: Path, fake_gh: Callable
) -> None:
    calls = fake_gh((0, ""))

    assert checker.check_submodule_pins(_git(repo, "rev-parse", "HEAD"), repo) == 0

    # The staged pin is looked up, not the one in HEAD.
    assert calls == [("owner/dict", OUR_PIN)]


def test_gitmodules_path_without_a_pointer_is_reported(
    repo: Path, fake_gh: Callable, capsys: pytest.CaptureFixture[str]
) -> None:
    """A submodule of ours alone: upstream has no pointer to compare with."""
    fake_gh((0, ""))
    with (repo / ".gitmodules").open("a", encoding="utf-8") as file:
        file.write(
            '[submodule "ours"]\n\tpath = resources/ours\n'
            "\turl = https://github.com/owner/ours.git\n"
        )

    assert checker.check_submodule_pins(_git(repo, "rev-parse", "HEAD"), repo) == 1

    assert "no pointer in our index: resources/ours" in capsys.readouterr().out
