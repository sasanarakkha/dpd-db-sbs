"""Test Markdown vocabulary and abbreviation generation for dpd-pali-courses."""

import csv
import sys
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from db.models import SBS, Base, DpdHeadword
from scripts.export import vocab_abbrev_pali_course as vocab

# lemma, class number, class of the Anki deck
WORDS: tuple[tuple[str, int | str, int | str], ...] = (
    ("numbered 3", 3, 3),
    ("numbered 2 b", 2, 2),
    ("numbered 2 a", 2, 2),
    ("unnumbered b", "", 2),
    ("unnumbered a", "", 2),
    ("unnumbered later", "", 3),
    ("number above page", 5, 2),
    ("later class", 2, 3),
    ("class zero", 2, 0),
    ("class zero unnumbered", "", 0),
    ("no class", 2, ""),
)


@pytest.fixture
def db_session() -> Iterator[Session]:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        for number, (lemma, sbs_class, class_anki) in enumerate(WORDS, start=1):
            headword = DpdHeadword(id=number, lemma_1=lemma, pos="noun")
            headword.sbs = SBS(id=number, sbs_class=sbs_class, class_anki=class_anki)
            session.add(headword)
        session.commit()
        yield session


def _rows(page: Path) -> list[tuple[str, str]]:
    """Return lemma and "cl." cell of every table row."""
    lines = page.read_text(encoding="utf-8").splitlines()
    cells = [line.split("|") for line in lines if line.startswith("|")]
    return [(row[1].strip(), row[-2].strip()) for row in cells[2:]]


def test_generate_vocab(db_session: Session, tmp_path: Path) -> None:
    """Cumulative pages, words without a number last, class 0 left out."""
    vocab.generate_vocab(db_session, tmp_path)

    assert _rows(tmp_path / "vocab" / "class-02.md") == [
        ("numbered 2 a", "2"),
        ("numbered 2 b", "2"),
        ("unnumbered a", ""),
        ("unnumbered b", ""),
    ]
    assert _rows(tmp_path / "vocab" / "class-03.md") == [
        ("later class", "2"),
        ("numbered 2 a", "2"),
        ("numbered 2 b", "2"),
        ("numbered 3", "3"),
        ("unnumbered a", ""),
        ("unnumbered b", ""),
        ("unnumbered later", ""),
    ]
    assert ("number above page", "5") in _rows(tmp_path / "vocab" / "class-05.md")


def test_generate_vocab_reports_words_without_number(
    db_session: Session, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    vocab.generate_vocab(db_session, tmp_path)

    assert "3 words without a class number" in capsys.readouterr().out


def test_generate_vocab_index(tmp_path: Path) -> None:
    """Test that index file is generated correctly."""
    vocab_dir = tmp_path / "vocab"
    vocab_dir.mkdir(parents=True)
    (vocab_dir / "class-02.md").write_text("class 2", encoding="utf-8")
    (vocab_dir / "class-03.md").write_text("class 3", encoding="utf-8")

    vocab.generate_vocab_index(tmp_path)

    content = (vocab_dir / "index.md").read_text(encoding="utf-8")
    assert "# Vocabulary Reference" in content
    assert "[Class 2](class-02.md)" in content
    assert "[Class 3](class-03.md)" in content


def test_generate_abbreviations(tmp_path: Path) -> None:
    """Test that abbreviations file is generated correctly."""
    mock_pth = MagicMock()
    tsv_path = tmp_path / "abbreviations.tsv"
    mock_pth.abbreviations_tsv_path = tsv_path
    with open(tsv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(
            [
                ["abbrev", "meaning", "pāli", "example", "explanation", "ru_abbrev"],
                ["acc", "accusative", "upayoga", "taṃ", "direct object", "вин"],
                ["M", "Masculine", "pullinga", "puriso", "male gender", "М"],
                ["ca", "conjunction", "nipāta", "ca", "and", "и"],
            ]
        )

    assert vocab.generate_abbreviations(mock_pth, tmp_path)

    content = (tmp_path / "abbreviations.md").read_text(encoding="utf-8")
    assert "# Abbreviations" in content
    assert "| abbrev | meaning | pāli | example | explanation |" in content
    assert "| acc | accusative | upayoga | taṃ | direct object |" in content
    assert "| ca | conjunction | nipāta | ca | and |" in content
    assert "| M |" not in content  # uppercase abbreviations are filtered out


def _run_main(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    abbreviations_ok: bool,
    commit_result: str,
) -> None:
    """Run main() with every step replaced: no database and no git."""
    monkeypatch.setattr(sys, "argv", ["vocab", "--output-dir", str(tmp_path)])
    monkeypatch.setattr(vocab, "get_db_session", MagicMock())
    monkeypatch.setattr(vocab, "generate_vocab", MagicMock())
    monkeypatch.setattr(vocab, "generate_vocab_index", MagicMock())
    monkeypatch.setattr(
        vocab, "generate_abbreviations", MagicMock(return_value=abbreviations_ok)
    )
    monkeypatch.setattr(
        vocab, "commit_generated", MagicMock(return_value=commit_result)
    )
    vocab.main()


def test_main_ends_normally(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _run_main(monkeypatch, tmp_path, True, "committed")


def test_main_exit_code_1_if_abbreviations_fail(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    with pytest.raises(SystemExit) as error:
        _run_main(monkeypatch, tmp_path, False, "committed")

    assert error.value.code == 1


def test_main_exit_code_1_if_commit_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    with pytest.raises(SystemExit) as error:
        _run_main(monkeypatch, tmp_path, True, "failed")

    assert error.value.code == 1


def test_generate_abbreviations_without_source_fails(tmp_path: Path) -> None:
    mock_pth = MagicMock()
    mock_pth.abbreviations_tsv_path = tmp_path / "missing.tsv"

    assert not vocab.generate_abbreviations(mock_pth, tmp_path)
