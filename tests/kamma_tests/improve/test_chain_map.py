"""Tests for chain_map.py with a small git repository."""

import json
import subprocess
from pathlib import Path

import pytest

from kamma.improve.scripts.chain_map import Files, chain_lines, rest_lines, walk

UPSTREAM = {
    "tools/printer.py": "import tools.deep\n",
    "tools/deep.py": "x = 1\n",
}
OURS = {
    ".github/workflows/release.yml": (
        "run: uv run python exporter/main_ru.py\n"
        "# run: uv run python exporter/old.py\n"
        "run: bash scripts/make.sh\n"
    ),
    "exporter/main_ru.py": '"""See exporter/old.py for more."""\nfrom tools import printer\n',
    "exporter/old.py": "x = 1\n",
    "exporter/copy_ru.py": "from exporter.late import x\n",
    "exporter/late.py": "x = 1\n",
    "scripts/make.sh": (
        "dpd-build && echo old twice\n"
        "uv run python -m exporter.copy_ru\n"
        '"${ROOT}/scripts/by_variable.sh"\n'
        "twice\n"
        "ls tests/test_main.py archive/gone.py\n"
    ),
    "scripts/cl/dpd-build": "#!/bin/bash\n./scripts/start.py\n",
    "scripts/by_variable.sh": "ls pages/a_ru.py.\n",
    "scripts/cl/old": "#!/bin/bash\n",
    "scripts/cl/twice": "#!/bin/bash\n",
    "scripts/other/twice": "#!/bin/bash\n",
    "pages/a_ru.py": "x = 1\n",
    "archive/gone.py": "x = 1\n",
    "scripts/start.py": 'import subprocess\nsubprocess.run(["exporter/main_ru.py"])\n',
    "tests/test_main.py": "import exporter.main_ru\n",
}


def git(root: Path, *args: str) -> str:
    user = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    return subprocess.run(
        ["git", *user, *args], cwd=root, capture_output=True, text=True, check=True
    ).stdout.strip()


def commit(root: Path, texts: dict[str, str]) -> None:
    for path, text in texts.items():
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "x")


@pytest.fixture
def files(tmp_path: Path) -> Files:
    git(tmp_path, "init", "-q")
    commit(tmp_path, UPSTREAM)
    accepted = {
        "last_accepted_upstream_sha": git(tmp_path, "rev-parse", "HEAD"),
        "last_accepted_upstream_ref": "upstream/main",
    }
    registry = {"russian_copies": {"exporter/copy_ru.py": {}, "pages/": {}}}
    sync = "kamma/upstream_sync"
    state = {
        f"{sync}/accepted_sync.json": json.dumps(accepted),
        f"{sync}/registry.json": json.dumps(registry),
    }
    commit(tmp_path, OURS | state)
    return Files(tmp_path)


def test_follows_workflow_shell_command_module_and_import(files: Files) -> None:
    steps = walk(files, [".github/workflows/release.yml"])
    assert {path: step.owner for path, step in steps.items()} == {
        ".github/workflows/release.yml": "own",
        "exporter/main_ru.py": "own",
        "scripts/make.sh": "own",
        "tools/printer.py": "upstream",
        "scripts/cl/dpd-build": "own",
        "exporter/copy_ru.py": "copy",
        "scripts/start.py": "own",
        "exporter/late.py": "own",
        "scripts/by_variable.sh": "own",
        "pages/a_ru.py": "copy",
    }


def test_names_everybody_who_uses_a_file(files: Files) -> None:
    steps = walk(files, [".github/workflows/release.yml"])
    assert steps["exporter/main_ru.py"].named_by == [
        ".github/workflows/release.yml",
        "scripts/start.py",
    ]
    assert (
        "own | exporter/main_ru.py | 2 | .github/workflows/release.yml and 1 more"
        in chain_lines(steps)
    )


def test_rest_has_what_only_comments_and_docstrings_name(files: Files) -> None:
    steps = walk(files, [".github/workflows/release.yml"])
    assert rest_lines(files, steps) == [
        "Our scripts outside these chains: 4",
        "exporter/old.py",
        "scripts/cl/old",
        "scripts/cl/twice",
        "scripts/other/twice",
    ]


def test_folder_stands_for_our_scripts_in_it(files: Files) -> None:
    assert files.expand("exporter") == [
        "exporter/late.py",
        "exporter/main_ru.py",
        "exporter/old.py",
    ]


def test_unknown_start_stops(files: Files) -> None:
    with pytest.raises(SystemExit, match="Not in git"):
        files.expand("scripts/missing.sh")
