"""Tests for deck update shell helper behavior."""

import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
UPDATE_DECKS = REPO_ROOT / "scripts" / "bash" / "update_decks.sh"

# the calls after which nothing may run if they fail
STOPPING_CALLS = (
    "scripts/change_in_db/source_cleanup.py",
    "scripts/change_in_db/example_cleanup.py",
    "scripts/change_in_db/update_sbs_chants_in_db.py",
    "scripts/change_in_db/dhp_examples_copy.py",
    "scripts/change_in_db/sbs_example_shift.py",
    "scripts/change_in_db/class_relation.py",
    "scripts/export/vocab_abbrev_pali_course.py",
    "scripts/export/sbs_anki_apkg.py",
    "scripts/bash/move_class.sh",
    "scripts/bash/move_decks.sh",
    "scripts/upload.sh",
)

# Both stubs use shell builtins only. The first one answers "y" to every question.
FAKE_UV = """#!/bin/sh
printf 'uv %s\\n' "$*" >> "$HOME/calls.log"
case "$*" in *tools/ask.py*) printf y ;; esac
if [ -n "$FAIL_AT" ]; then
    case "$*" in *"$FAIL_AT"*) exit 1 ;; esac
fi
exit 0
"""
FAKE_BASH = """#!/bin/sh
printf 'bash %s\\n' "$*" >> "$HOME/calls.log"
if [ -n "$FAIL_AT" ]; then
    case "$*" in *"$FAIL_AT"*) exit 1 ;; esac
fi
exit 0
"""


def _run_update_decks(home: Path, fail_at: str) -> tuple[int, list[str]]:
    """Run the script where `uv` and `bash` are stubs and PATH holds nothing else.

    No git, network, upload or real home folder can be reached from it.
    """
    (home / "Documents" / "dpd-db").mkdir(parents=True)
    bin_dir = home / "bin"
    bin_dir.mkdir()
    for name, text in (("uv", FAKE_UV), ("bash", FAKE_BASH)):
        stub = bin_dir / name
        stub.write_text(text, encoding="utf-8")
        stub.chmod(0o755)
    result = subprocess.run(
        ["/bin/bash", str(UPDATE_DECKS)],
        env={"HOME": str(home), "PATH": str(bin_dir), "FAIL_AT": fail_at},
        cwd=home,
        input="\n",
        text=True,
        capture_output=True,
        check=False,
        timeout=60,
    )
    log = (home / "calls.log").read_text(encoding="utf-8")
    return result.returncode, log.splitlines()


def test_update_decks_runs_to_the_end_when_all_succeeds(tmp_path: Path) -> None:
    returncode, calls = _run_update_decks(tmp_path, fail_at="")

    assert returncode == 0
    for script in STOPPING_CALLS:
        assert any(script in call for call in calls), script
    assert "what have to be done has been done!" in calls[-2]


@pytest.mark.parametrize("script", STOPPING_CALLS)
def test_update_decks_stops_at_the_failed_script(tmp_path: Path, script: str) -> None:
    returncode, calls = _run_update_decks(tmp_path, fail_at=script)

    assert returncode == 1
    assert script in calls[-1], calls[-1]


def test_update_decks_uses_pali_course_push_helper() -> None:
    """The vocab branch must push courses changes without leaving dpd-db."""
    script = UPDATE_DECKS.read_text()
    helper_call = 'bash "$PROJECT_DIR/scripts/bash/pali_vocab_push.sh"'
    vocab_prompt = '"need to push vocab for classes?"'
    grammar_prompt = '"need to make updated grammar.csv?"'

    assert "git-push" not in script
    assert helper_call in script
    assert script.index(vocab_prompt) < script.index(helper_call)
    assert script.index(helper_call) < script.index(grammar_prompt)
    assert (
        'cd "$PROJECT_DIR"'
        in script[script.index(helper_call) : script.index(grammar_prompt)]
    )


def test_patimokkha_deck_reads_local_source_without_download() -> None:
    """The Pātimokkha deck is built from the local TSV: no Sheet download, no xlsx2csv."""
    script = UPDATE_DECKS.read_text()
    assert "scripts/work_with_csv/pat_for_anki.py" in script
    assert "download_patimokkha" not in script
    assert "xlsx2csv" not in script
