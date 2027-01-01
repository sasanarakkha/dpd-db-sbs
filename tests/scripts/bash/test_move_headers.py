"""Run move_class.sh and move_decks.sh on a temporary home folder: headerless release CSVs and failed copies."""

import hashlib
import os
import shutil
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
DECKS = "Documents/dpd-db/temp/anki_decks"

CLASS_APKGS = (
    "vocab_pali_class",
    "grammar_pali_class",
    "roots_pali_class",
    "phonetic_changes_pali_class",
    "common_roots",
    "suttas_advanced_pali_class",
)
DECKS_APKGS = (
    "pali_patimokkha_word_by_word",
    "pali_slovar",
    "sbs_pali_english_vocab",
    "pali_dhp_vocab",
    "pali_parittas",
    "pali_bhikkhu_vibhanga",
)
DECKS_CSVS = (
    "anki_patimokkha",
    "anki_dps",
    "anki_sbs",
    "anki_dhp",
    "anki_parittas",
    "anki_vibhanga",
    "sbs_rus",
)


@pytest.fixture
def home(tmp_path: Path) -> Path:
    """A home folder with the source and target folders, and a `uv` that does nothing."""
    for folder in (
        TEMP_PUSH,
        DECKS,
        f"{CSVS}/pali_class/grammar",
        f"{CLASS_FILESRV}/csvs",
        f"{DECKS_FILESRV}/Pātimokkha Word By Word",
        f"{DECKS_FILESRV}/Пали Словарь Анки",
        f"{DECKS_FILESRV}/SBS Pāli-English Vocab",
        f"{DECKS_FILESRV}/DHP Vocab",
        # the script uses both spellings: one folder on macOS, two on Linux
        f"{DECKS_FILESRV}/DHP vocab",
        f"{DECKS_FILESRV}/Parittas",
        f"{DECKS_FILESRV}/Vibhanga",
    ):
        (tmp_path / folder).mkdir(parents=True, exist_ok=True)
    fake_uv = tmp_path / "bin" / "uv"
    fake_uv.parent.mkdir()
    fake_uv.write_text(
        '#!/bin/sh\nprintf "%s\\n" "$*" >> "$HOME/uv.log"\n', encoding="utf-8"
    )
    fake_uv.chmod(0o755)
    return tmp_path


def _write_class_sources(home: Path) -> None:
    source = home / CSVS / "pali_class"
    for name in CLASS_HEADER_FILES:
        (source / name).write_text(WITH_HEADER, encoding="utf-8")
    for name in CLASS_PLAIN_FILES:
        (source / name).write_text(WITHOUT_HEADER, encoding="utf-8")
    for name in CLASS_APKGS:
        (home / DECKS / f"{name}.apkg").write_text(name, encoding="utf-8")


def _write_deck_sources(home: Path) -> None:
    for name in DECKS_CSVS:
        text = WITH_HEADER if name == "anki_patimokkha" else WITHOUT_HEADER
        (home / CSVS / f"{name}.csv").write_text(text, encoding="utf-8")
    for name in DECKS_APKGS:
        (home / DECKS / f"{name}.apkg").write_text(name, encoding="utf-8")


def _run(script: str, home: Path, exit_code: int = 0) -> list[str]:
    """Run the script and return the lines it printed in red."""
    env = os.environ | {
        "HOME": str(home),
        "PATH": f"{home / 'bin'}:{os.environ['PATH']}",
    }
    result = subprocess.run(
        ["bash", str(BASH_DIR / script)], env=env, check=False, capture_output=True
    )
    assert result.returncode == exit_code, result.stderr.decode()
    log = (home / "uv.log").read_text(encoding="utf-8")
    return [line for line in log.splitlines() if "-c red" in line]


def _hashes(folder: Path) -> dict[Path, str]:
    return {
        path: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in folder.rglob("*.csv")
    }


def test_move_class_removes_the_header_lines(home: Path) -> None:
    source = home / CSVS / "pali_class"
    _write_class_sources(home)
    before = _hashes(source)

    assert _run("move_class.sh", home) == []

    for name, release_name in (CLASS_HEADER_FILES | CLASS_PLAIN_FILES).items():
        for copy in (
            home / TEMP_PUSH / release_name,
            home / CLASS_FILESRV / "csvs" / name,
        ):
            assert copy.read_text(encoding="utf-8") == WITHOUT_HEADER, copy
    assert _hashes(source) == before


def test_move_decks_removes_the_header_line(home: Path) -> None:
    source = home / CSVS
    _write_deck_sources(home)
    before = _hashes(source)

    assert _run("move_decks.sh", home) == []

    for copy in (
        home / TEMP_PUSH / "patimokkha-word-by-word.csv",
        home / DECKS_FILESRV / "Pātimokkha Word By Word/patimokkha-word-by-word.csv",
        home / TEMP_PUSH / "dhp-vocab.csv",
        home / DECKS_FILESRV / "DHP Vocab/dhp-vocab.csv",
    ):
        assert copy.read_text(encoding="utf-8") == WITHOUT_HEADER, copy
    assert _hashes(source) == before


def test_move_class_reports_a_missing_file(home: Path) -> None:
    _write_class_sources(home)
    (home / DECKS / "vocab_pali_class.apkg").unlink()

    red = _run("move_class.sh", home, exit_code=1)

    assert "The following copies failed:" in red[0]
    assert len(red) == 3
    assert all("vocab_pali_class.apkg" in line for line in red[1:])
    # the copy before and after the missing file in the script still happen
    assert (home / TEMP_PUSH / "grammar-pali-class.apkg").exists()
    assert (home / TEMP_PUSH / "ru-grammar-pali-class-gramm.csv").exists()


def test_move_class_reports_a_missing_folder(home: Path) -> None:
    _write_class_sources(home)
    shutil.rmtree(home / CSVS / "pali_class")

    red = _run("move_class.sh", home, exit_code=1)

    assert "The following copies failed:" in red[0]
    assert any("pali_class/ →" in line for line in red[1:])
    assert len(list((home / TEMP_PUSH).glob("*.apkg"))) == len(CLASS_APKGS)


@pytest.mark.parametrize("missing", ["anki_patimokkha.csv", "anki_dps.csv"])
def test_move_decks_reports_a_missing_file(home: Path, missing: str) -> None:
    _write_deck_sources(home)
    (home / CSVS / missing).unlink()

    red = _run("move_decks.sh", home, exit_code=1)

    assert "The following copies failed:" in red[0]
    assert len(red) == 3
    assert all(missing in line for line in red[1:])
    assert (home / TEMP_PUSH / "sbs-rus.csv").exists()
    assert (home / TEMP_PUSH / "vibhanga.apkg").exists()


def test_no_file_with_a_header_line_stays_on_the_file_server(home: Path) -> None:
    """If the header line cannot be removed, the file must not be there at all."""
    _write_class_sources(home)
    fake_tail = home / "bin" / "tail"
    fake_tail.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    fake_tail.chmod(0o755)

    red = _run("move_class.sh", home, exit_code=1)

    assert any("common_roots.csv" in line for line in red)
    csvs = home / CLASS_FILESRV / "csvs"
    copied = {str(path.relative_to(csvs)) for path in csvs.rglob("*.csv")}
    assert copied == set(CLASS_PLAIN_FILES)
