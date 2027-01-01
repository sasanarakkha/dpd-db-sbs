"""Run move_class.sh and move_decks.sh on a temporary home folder: the released CSVs must have no header line."""

import hashlib
import os
import subprocess
from pathlib import Path

import pytest

BASH_DIR = Path(__file__).resolve().parents[3] / "scripts" / "bash"
TEMP_PUSH = "Documents/sasanarakkha/study-tools/temp-push"
CSVS = "Documents/dpd-db/temp/anki_csvs"
FILESRV = "filesrv1/share1/Sharing between users"
CLASS_FILESRV = f"{FILESRV}/13 For Pāli class/Anki Decks"
DECKS_FILESRV = f"{FILESRV}/1 For Everyone/Software/Anki (learning tool)"

CLASS_HEADER_FILES = {
    "common_roots.csv": "common-roots.csv",
    "ru_common_roots.csv": "ru-common-roots.csv",
    "grammar/cl_sum_abbr.csv": "grammar-pali-class-abbr.csv",
    "grammar/cl_sum_gramm.csv": "grammar-pali-class-gramm.csv",
    "grammar/cl_sum_sandhi.csv": "grammar-pali-class-sandhi.csv",
    "grammar/ru_cl_sum_gramm.csv": "ru-grammar-pali-class-gramm.csv",
}
CLASS_PLAIN_FILES = {
    "class_all.csv": "vocab-pali-class.csv",
    "phonetic_class.csv": "phonetic-pali-class.csv",
    "roots_class.csv": "roots-pali-class.csv",
    "suttas_class.csv": "suttas-advanced-pali-class.csv",
}
WITH_HEADER = "id\tpali\n1\tā\n2\tb\n"
WITHOUT_HEADER = "1\tā\n2\tb\n"


@pytest.fixture
def home(tmp_path: Path) -> Path:
    """A home folder with the source and target folders, and a `uv` that does nothing."""
    for folder in (
        TEMP_PUSH,
        "Documents/dpd-db/temp/anki_decks",
        f"{CSVS}/pali_class/grammar",
        f"{CLASS_FILESRV}/csvs",
        f"{DECKS_FILESRV}/Pātimokkha Word By Word",
        f"{DECKS_FILESRV}/DHP Vocab",
    ):
        (tmp_path / folder).mkdir(parents=True)
    fake_uv = tmp_path / "bin" / "uv"
    fake_uv.parent.mkdir()
    fake_uv.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    fake_uv.chmod(0o755)
    return tmp_path


def _run(script: str, home: Path) -> None:
    env = os.environ | {
        "HOME": str(home),
        "PATH": f"{home / 'bin'}:{os.environ['PATH']}",
    }
    subprocess.run(
        ["bash", str(BASH_DIR / script)], env=env, check=True, capture_output=True
    )


def _hashes(folder: Path) -> dict[Path, str]:
    return {
        path: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in folder.rglob("*.csv")
    }


def test_move_class_removes_the_header_lines(home: Path) -> None:
    source = home / CSVS / "pali_class"
    for name in CLASS_HEADER_FILES:
        (source / name).write_text(WITH_HEADER, encoding="utf-8")
    for name in CLASS_PLAIN_FILES:
        (source / name).write_text(WITHOUT_HEADER, encoding="utf-8")
    before = _hashes(source)

    _run("move_class.sh", home)

    for name, release_name in (CLASS_HEADER_FILES | CLASS_PLAIN_FILES).items():
        for copy in (
            home / TEMP_PUSH / release_name,
            home / CLASS_FILESRV / "csvs" / name,
        ):
            assert copy.read_text(encoding="utf-8") == WITHOUT_HEADER, copy
    assert _hashes(source) == before


def test_move_decks_removes_the_header_line(home: Path) -> None:
    source = home / CSVS
    (source / "anki_patimokkha.csv").write_text(WITH_HEADER, encoding="utf-8")
    (source / "anki_dhp.csv").write_text(WITHOUT_HEADER, encoding="utf-8")
    before = _hashes(source)

    _run("move_decks.sh", home)

    for copy in (
        home / TEMP_PUSH / "patimokkha-word-by-word.csv",
        home / DECKS_FILESRV / "Pātimokkha Word By Word/patimokkha-word-by-word.csv",
        home / TEMP_PUSH / "dhp-vocab.csv",
        home / DECKS_FILESRV / "DHP Vocab/dhp-vocab.csv",
    ):
        assert copy.read_text(encoding="utf-8") == WITHOUT_HEADER, copy
    assert _hashes(source) == before
