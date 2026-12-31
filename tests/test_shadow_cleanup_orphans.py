"""Tests for tests/test_shadow_cleanup.py: which files are orphans, and what --apply deletes."""

import json
import subprocess
from pathlib import Path

import pytest

from tests.test_shadow_cleanup import find_orphans, main, retire_files, run_git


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

    assert retire_files(["stray.py"]) is True
    assert not path.exists()
    assert run_git(["show", "HEAD:stray.py"]) == ["old"]


def test_retire_file_keeps_a_file_with_uncommitted_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _committed_file(tmp_path, "stray.py")
    path.write_text("new work\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert retire_files(["stray.py"]) is False
    assert path.read_text(encoding="utf-8") == "new work\n"


def test_retire_file_keeps_an_untracked_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _committed_file(tmp_path, "stray.py")
    untracked = tmp_path / "untracked.py"
    untracked.write_text("only copy\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert retire_files(["untracked.py"]) is False
    assert untracked.exists()


def test_retire_files_deletes_nothing_if_one_file_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _committed_file(tmp_path, "stray.py")
    (tmp_path / "untracked.py").write_text("only copy\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert retire_files(["stray.py", "untracked.py"]) is False
    assert path.exists()


def test_retire_files_takes_a_path_literally(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _committed_file(tmp_path, "keep*.txt")
    other = _committed_file(tmp_path, "keep1.txt")
    monkeypatch.chdir(tmp_path)

    assert retire_files(["keep*.txt"]) is True
    assert other.exists()


def _apply(
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    files: dict[str, str],
    upstream: bool = True,
    shadows: dict[str, dict[str, str]] | None = None,
) -> set[str]:
    """Run main() with --apply on app/ in a new repo; return the files left in app/."""
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    registry = {"russian_copies": shadows or {}}
    all_files = {
        "README.md": "readme\n",
        "kamma/upstream_sync/registry.json": json.dumps(registry),
    }
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    for name, text in all_files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run([*git, "commit", "-qm", "upstream"], cwd=repo, check=True)
    if upstream:
        subprocess.run(["git", "branch", "as_upstream"], cwd=repo, check=True)
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run([*git, "commit", "-qm", "fork"], cwd=repo, check=True)
    monkeypatch.chdir(repo)
    monkeypatch.setattr("sys.argv", ["cleanup", "--folder", "app/", "--apply"])
    main()
    return {p.name for p in (repo / "app").glob("*")}


def test_apply_deletes_an_unused_orphan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {"app/stray_tool.py": "x = 1\n"}
    assert _apply(tmp_path, monkeypatch, files) == set()


def test_apply_deletes_nothing_without_the_upstream_branch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {"app/stray_tool.py": "x = 1\n"}
    left = _apply(tmp_path, monkeypatch, files, upstream=False)
    assert left == {"stray_tool.py"}


@pytest.mark.parametrize(
    ("user", "text"),
    [
        ("ci/job.yml", "run: python app/stray_tool.py\n"),
        ("bin/launcher", "#!/bin/bash\npython app/stray_tool.py\n"),
    ],
)
def test_apply_keeps_an_orphan_used_by_any_text_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, user: str, text: str
) -> None:
    files = {"app/stray_tool.py": "x = 1\n", user: text}
    assert _apply(tmp_path, monkeypatch, files) == {"stray_tool.py"}


def test_apply_keeps_an_imported_orphan_with_a_short_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {"app/util.py": "x = 1\n", "run.py": "from app.util import x\n"}
    assert _apply(tmp_path, monkeypatch, files) == {"util.py"}


SHADOW = {"app/local_copy_ru.py": {"upstream": "app/stray_tool.py"}}


def test_apply_deletes_an_unused_orphan_with_its_shadow(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {"app/stray_tool.py": "x = 1\n", "app/local_copy_ru.py": "y = 1\n"}
    assert _apply(tmp_path, monkeypatch, files, shadows=SHADOW) == set()


def test_apply_keeps_both_files_if_the_shadow_is_used(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {
        "app/stray_tool.py": "x = 1\n",
        "app/local_copy_ru.py": "y = 1\n",
        "run.py": "from app.local_copy_ru import y\n",
    }
    left = _apply(tmp_path, monkeypatch, files, shadows=SHADOW)
    assert left == {"stray_tool.py", "local_copy_ru.py"}
