"""Golden-master tests for anki_csv.py — pure/logic function outputs."""

import csv
import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from unittest.mock import MagicMock, patch

import pytest

from db.models import SBS, DpdHeadword, Russian
from scripts.export import anki_csv, anki_rows_sbs
from scripts.export.sbs_anki_deck_config import DECKS, DeckSpec
from tools.paths_dps import DPSPaths
from tools.sbs_table_functions import recalculate_all_sbs_indices

FIXTURE_PATH = Path(__file__).parent / "test_anki_csv_fixtures.json"
FIXTURES: dict = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def test_join() -> None:
    cases = FIXTURES["join"]
    for key, args in _join_args().items():
        assert anki_csv.join(*args) == cases[key], f"join failed for {key}"


def _join_args():
    return {
        "empty": (),
        "single": ("hello",),
        "multiple": ("foo", "bar", "baz"),
        "with_spaces": ("foo bar", "baz"),
        "with_none": ("foo", None, "baz"),
        "all_none": (None, None),
    }


def test_none_to_empty() -> None:
    cases = FIXTURES["none_to_empty"]
    inputs = {
        "all_strings": ["a", "b", "c"],
        "all_none": [None, None],
        "mixed": ["a", None, "b", None],
        "empty_list": [],
    }
    for key in cases:
        assert anki_csv.none_to_empty(inputs[key]) == cases[key]


def test_get_feedback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(anki_rows_sbs, "current_date_year", "26-07-01")
    cases = FIXTURES["get_feedback"]
    for deck in ("dps", "sbs", "dhp"):
        hw = MagicMock()
        hw.lemma_1 = "kamma"
        assert anki_rows_sbs.get_feedback(hw, deck) == cases[f"{deck}_deck"]


def _deck_values(slug: str, hw: object, *names: str) -> list[str]:
    """The values of the named fields of a deck, as its CSV row gets them."""
    [deck] = [d for d in DECKS if d.slug == slug]
    return anki_csv.none_to_empty([deck.field_map[name](hw) for name in names])


ROOT_FIELDS = (
    "sanskrit_root",
    "sanskrit_root_meaning",
    "sanskrit_root_class",
    "root",
    "root_has_verb",
    "root_group",
    "root_sign",
    "root_meaning",
    "root_base",
)
GRAMMAR_FIELDS = (
    "grammar",
    "neg",
    "verb",
    "trans",
    "plus_case",
    "meaning",
    "meaning_lit",
)
CONSTRUCTION_FIELDS = (
    "construction",
    "derivative",
    "suffix",
    "phonetic",
    "compound_type",
    "compound_construction",
)
SBS_FIELDS = (
    "sbs_source_1",
    "sbs_sutta_1",
    "sbs_example_1",
    "sbs_chant_pali_1",
    "sbs_chant_eng_1",
    "sbs_chapter_1",
    "sbs_source_2",
    "sbs_sutta_2",
    "sbs_example_2",
    "sbs_chant_pali_2",
    "sbs_chant_eng_2",
    "sbs_chapter_2",
    "antonym",
    "synonym",
    "variant",
    "commentary",
    "notes",
)


def test_root_fields_with_rt() -> None:
    expected = FIXTURES["get_root_info"]["with_rt"]
    hw = MagicMock()
    hw.root_key = "√gam 1"
    hw.rt = MagicMock()
    hw.rt.sanskrit_root = "√gam"
    hw.rt.sanskrit_root_meaning = "to go"
    hw.rt.sanskrit_root_class = "1"
    hw.rt.root_has_verb = "･"
    hw.rt.root_group = "gaccha"
    hw.rt.root_meaning = "to go"
    hw.root_sign = "a"
    hw.root_base = "gam"
    assert _deck_values("vocab_pali_class", hw, *ROOT_FIELDS) == expected


def test_root_fields_without_rt() -> None:
    expected = FIXTURES["get_root_info"]["without_rt"]
    hw = MagicMock()
    hw.root_key = "√kar 1"
    hw.rt = None
    hw.root_sign = ""
    hw.root_base = ""
    assert _deck_values("vocab_pali_class", hw, *ROOT_FIELDS) == anki_csv.none_to_empty(
        expected
    )


def test_grammar_and_meaning_fields() -> None:
    cases = FIXTURES["get_grammar_and_meaning"]
    hw_m1 = MagicMock()
    hw_m1.grammar = "pr"
    hw_m1.neg = "neg"
    hw_m1.verb = "kar"
    hw_m1.trans = "act"
    hw_m1.plus_case = "acc"
    hw_m1.meaning_1 = "to do"
    hw_m1.meaning_2 = "to make"
    hw_m1.meaning_lit = "lit. to carry"
    values = _deck_values("vocab_pali_class", hw_m1, *GRAMMAR_FIELDS)
    assert values == cases["with_meaning_1"]

    hw_m2 = MagicMock()
    hw_m2.grammar = "pr"
    hw_m2.neg = "neg"
    hw_m2.verb = "kar"
    hw_m2.trans = "act"
    hw_m2.plus_case = "acc"
    hw_m2.meaning_1 = None
    hw_m2.meaning_2 = "alternative meaning"
    hw_m2.meaning_lit = None
    values = _deck_values("vocab_pali_class", hw_m2, *GRAMMAR_FIELDS)
    assert values == anki_csv.none_to_empty(cases["with_meaning_2"])


def test_construction_fields() -> None:
    cases = FIXTURES["get_construction"]

    hw = MagicMock()
    hw.construction = "kar + a"
    hw.derivative = "√"
    hw.suffix = "a"
    hw.phonetic = "kar + a → kara"
    hw.compound_type = "tappurisa"
    hw.compound_construction = "kamma + dha"
    values = _deck_values("vocab_pali_class", hw, *CONSTRUCTION_FIELDS)
    assert values == cases["with_construction"]

    hw2 = MagicMock()
    hw2.construction = None
    hw2.derivative = ""
    hw2.suffix = ""
    hw2.phonetic = None
    hw2.compound_type = ""
    hw2.compound_construction = ""
    values = _deck_values("vocab_pali_class", hw2, *CONSTRUCTION_FIELDS)
    assert values == anki_csv.none_to_empty(cases["without_construction"])


def test_sbs_fields() -> None:
    cases = FIXTURES["get_sbs_info"]

    hw = MagicMock()
    hw.sbs = MagicMock()
    hw.sbs.sbs_source_1 = "AN 1.1\nline2"
    hw.sbs.sbs_sutta_1 = "AN 1.1\ncontinuation"
    hw.sbs.sbs_example_1 = "Example text\nmore"
    hw.sbs.sbs_chant_pali_1 = "Karaṇīya-metta-sutta"
    hw.sbs.sbs_chant_eng_1 = "The Karaniya Sutta"
    hw.sbs.sbs_chapter_1 = "1"
    hw.sbs.sbs_source_2 = ""
    hw.sbs.sbs_sutta_2 = ""
    hw.sbs.sbs_example_2 = ""
    hw.sbs.sbs_chant_pali_2 = ""
    hw.sbs.sbs_chant_eng_2 = ""
    hw.sbs.sbs_chapter_2 = ""
    hw.antonym = ""
    hw.synonym = ""
    hw.variant = ""
    hw.commentary = ""
    hw.notes = "Some note\nwith newline"
    assert _deck_values(
        "sbs_pali_english_vocab", hw, *SBS_FIELDS
    ) == anki_csv.none_to_empty(cases["with_sbs_chapter"])

    hw2 = MagicMock()
    hw2.sbs = SBS(**{column.name: "" for column in SBS.__table__.columns})
    hw2.antonym = None
    hw2.synonym = None
    hw2.variant = None
    hw2.commentary = None
    hw2.notes = "Some note\nwith newline"
    assert _deck_values(
        "sbs_pali_english_vocab", hw2, *SBS_FIELDS
    ) == anki_csv.none_to_empty(cases["empty_sbs_fields"])

    hw3 = MagicMock()
    hw3.sbs = SBS(**{column.name: "" for column in SBS.__table__.columns})
    hw3.antonym = "opposite"
    hw3.synonym = "same"
    hw3.variant = "var"
    hw3.commentary = "com"
    hw3.notes = None
    assert _deck_values(
        "sbs_pali_english_vocab", hw3, *SBS_FIELDS
    ) == anki_csv.none_to_empty(cases["no_sbs"])


def test_get_paritta_source() -> None:
    cases = FIXTURES["get_paritta_source"]

    def _check(key, hw):
        result = anki_rows_sbs.get_paritta_source(hw)
        assert list(result) == cases[key], f"get_paritta_source failed for {key}"

    hw1 = MagicMock()
    hw1.sbs = MagicMock()
    hw1.sbs.sbs_source_1 = "Khp 1"
    hw1.sbs.sbs_sutta_1 = "Khp 1"
    hw1.sbs.sbs_example_1 = "Karaṇīya-metta-sutta example text"
    hw1.sbs.sbs_chant_pali_1 = "Karaṇīya-metta-sutta"
    hw1.sbs.sbs_chant_pali_2 = "Something else"
    _check("chant_in_first", hw1)

    hw2 = MagicMock()
    hw2.sbs = MagicMock()
    hw2.sbs.sbs_source_1 = "AN 1"
    hw2.sbs.sbs_sutta_1 = "AN 1.1"
    hw2.sbs.sbs_example_1 = "AN example"
    hw2.sbs.sbs_chant_pali_1 = "Not a chant sutta"
    hw2.sbs.sbs_source_2 = "Khp 5"
    hw2.sbs.sbs_sutta_2 = "Khp 5"
    hw2.sbs.sbs_example_2 = "Ratana-sutta example"
    hw2.sbs.sbs_chant_pali_2 = "Ratana-sutta"
    _check("chant_in_second", hw2)

    hw3 = MagicMock()
    hw3.sbs = MagicMock()
    hw3.sbs.sbs_source_1 = "AN 1"
    hw3.sbs.sbs_sutta_1 = "AN 1.1"
    hw3.sbs.sbs_example_1 = "AN example"
    hw3.sbs.sbs_chant_pali_1 = "Unrelated chant"
    hw3.sbs.sbs_chant_pali_2 = ""
    _check("no_chant_match", hw3)

    hw4 = MagicMock()
    hw4.sbs = MagicMock()
    hw4.sbs.sbs_source_1 = None
    hw4.sbs.sbs_sutta_1 = None
    hw4.sbs.sbs_example_1 = None
    hw4.sbs.sbs_chant_pali_1 = ""
    hw4.sbs.sbs_chant_pali_2 = ""
    _check("sbs_is_none", hw4)


def test_get_example_for_class() -> None:
    cases = FIXTURES["get_example_for_class"]

    def _check(key, hw):
        result = anki_rows_sbs.get_example_for_class(hw)
        assert list(result) == cases[key], f"get_example_for_class failed for {key}"

    hw = MagicMock()
    hw.sbs = MagicMock()
    hw.sbs.class_example = "class example text"
    hw.sbs.class_source = "Class Src"
    hw.sbs.class_sutta = "Class Sut"
    hw.sbs.sbs_example_1 = ""
    hw.sbs.sbs_example_2 = ""
    hw.sbs.dhp_example = ""
    hw.sbs.pat_example = ""
    hw.sbs.vib_example = ""
    hw.sbs.discourses_example = ""
    hw.source_1 = None
    hw.sutta_1 = None
    hw.example_1 = None
    _check("class_example_priority", hw)

    hw2 = MagicMock()
    hw2.sbs = MagicMock()
    hw2.sbs.class_example = ""
    hw2.sbs.class_source = ""
    hw2.sbs.class_sutta = ""
    hw2.sbs.sbs_example_1 = "sbs1 example"
    hw2.sbs.sbs_source_1 = "SBS1 Src"
    hw2.sbs.sbs_sutta_1 = "SBS1 Sut"
    hw2.sbs.sbs_example_2 = ""
    hw2.sbs.dhp_example = ""
    hw2.sbs.pat_example = ""
    hw2.sbs.vib_example = ""
    hw2.sbs.discourses_example = ""
    hw2.source_1 = None
    hw2.sutta_1 = None
    hw2.example_1 = None
    _check("sbs1_example", hw2)

    hw3 = MagicMock()
    hw3.sbs = MagicMock()
    hw3.sbs.class_example = ""
    hw3.sbs.class_source = ""
    hw3.sbs.class_sutta = ""
    hw3.sbs.sbs_example_1 = ""
    hw3.sbs.sbs_example_2 = ""
    hw3.sbs.dhp_example = ""
    hw3.sbs.pat_example = ""
    hw3.sbs.vib_example = ""
    hw3.sbs.discourses_example = ""
    hw3.source_1 = "Src1"
    hw3.sutta_1 = "Sutta1"
    hw3.example_1 = "Ex1"
    _check("fallback_source_1", hw3)

    hw4 = MagicMock()
    hw4.sbs = MagicMock()
    hw4.sbs.class_example = ""
    hw4.sbs.class_source = ""
    hw4.sbs.class_sutta = ""
    hw4.sbs.sbs_example_1 = ""
    hw4.sbs.sbs_example_2 = ""
    hw4.sbs.dhp_example = ""
    hw4.sbs.pat_example = ""
    hw4.sbs.vib_example = ""
    hw4.sbs.discourses_example = ""
    hw4.source_1 = None
    hw4.sutta_1 = None
    hw4.example_1 = None
    hw4.source_2 = "Src2"
    hw4.sutta_2 = "Sutta2"
    hw4.example_2 = "Ex2"
    _check("fallback_source_2", hw4)

    hw5 = MagicMock()
    hw5.sbs = MagicMock()
    hw5.sbs.class_example = ""
    hw5.sbs.class_source = ""
    hw5.sbs.class_sutta = ""
    hw5.sbs.sbs_example_1 = ""
    hw5.sbs.sbs_example_2 = ""
    hw5.sbs.dhp_example = ""
    hw5.sbs.pat_example = ""
    hw5.sbs.vib_example = ""
    hw5.sbs.discourses_example = ""
    hw5.source_1 = None
    hw5.sutta_1 = None
    hw5.example_1 = None
    hw5.source_2 = None
    hw5.sutta_2 = None
    hw5.example_2 = None
    _check("no_fallback", hw5)

    hw6 = MagicMock()
    hw6.sbs = MagicMock()
    hw6.sbs.class_example = ""
    hw6.sbs.class_source = ""
    hw6.sbs.class_sutta = ""
    hw6.sbs.sbs_example_1 = ""
    hw6.sbs.sbs_example_2 = ""
    hw6.sbs.dhp_example = ""
    hw6.sbs.pat_example = ""
    hw6.sbs.vib_example = ""
    hw6.sbs.discourses_example = ""
    hw6.source_1 = None
    hw6.sutta_1 = None
    hw6.example_1 = None
    hw6.source_2 = None
    hw6.sutta_2 = None
    hw6.example_2 = None
    _check("sbs_is_none", hw6)


def test_fallback_example_has_no_raw_line_breaks() -> None:
    hw = DpdHeadword(source_1="SNP50", sutta_1="a\nb", example_1="c,\nd")
    hw.sbs = SBS()
    assert anki_rows_sbs.get_example_for_class(hw) == ("SNP50", "a<br>b", "c,<br>d")


def test_feedback_date_has_the_year() -> None:
    assert re.fullmatch(r"\d\d-\d\d-\d\d", anki_rows_sbs.current_date_year)


def test_russian_deck_has_the_russian_feedback_link() -> None:
    hw = DpdHeadword(lemma_1="kamma")
    russian = [deck.slug for deck in DECKS if "Пожалуйста" in _feedback(deck, hw)]
    assert russian == ["pali_slovar"]


def _feedback(deck: DeckSpec, hw: DpdHeadword) -> str:
    return deck.field_map["feedback"](hw) if deck.source == "db" else ""


def test_get_unique_example_2() -> None:
    cases = FIXTURES["get_unique_example_2"]

    sbs = MagicMock()
    sbs.class_example = "Unique class example sentence."
    sbs.sbs_example_1 = "A very different sentence about something else."
    sbs.sbs_source_1 = "AN 2"
    sbs.sbs_sutta_1 = "AN 2.1"
    sbs.sbs_example_2 = ""
    sbs.dhp_example = ""
    sbs.pat_example = ""
    sbs.vib_example = ""
    sbs.discourses_example = ""

    def _check(key, sbs):
        result = anki_rows_sbs.get_unique_example_2(sbs)
        assert list(result) == cases[key], f"get_unique_example_2 failed for {key}"

    _check("unique_found", sbs)

    sbs2 = MagicMock()
    sbs2.class_example = "The first sentence example."
    sbs2.sbs_example_1 = "The first sentence example."
    sbs2.sbs_source_1 = "AN 3"
    sbs2.sbs_sutta_1 = "AN 3.1"
    sbs2.sbs_example_2 = ""
    sbs2.dhp_example = ""
    sbs2.pat_example = ""
    sbs2.vib_example = ""
    sbs2.discourses_example = ""
    _check("similar_skipped", sbs2)

    sbs3 = MagicMock()
    sbs3.class_example = ""
    sbs3.sbs_example_1 = ""
    sbs3.sbs_example_2 = ""
    sbs3.dhp_example = ""
    sbs3.pat_example = ""
    sbs3.vib_example = ""
    sbs3.discourses_example = ""
    _check("all_empty", sbs3)

    assert list(anki_rows_sbs.get_unique_example_2(None)) == cases["sbs_is_none"]


def test_dhp_writes_translation_column(tmp_path: Path) -> None:
    headwords = [
        _blank_headword(dhp_source=source, dhp_example="manopubbaṅgamā dhammā")
        for source in ("DHP1", "DHP2")
    ]

    with patch(
        "tools.sbs_table_functions.SBS_table_tools.get_dhp_translation",
        return_value="Literal: x<br>Figurative: y",
    ):
        anki_csv.deck_csvs(_csv_paths(tmp_path), headwords, [])

    rows = _csv_lines(tmp_path / "anki_dhp.csv")

    assert len(rows) == 2
    translation_column_index = 29
    for row in rows:
        assert row[translation_column_index] == "Literal: x<br>Figurative: y"


SBS_SET = ("SN 1", "sbs sutta", "sbs text")


@pytest.mark.parametrize(
    ("own_set", "sbs_set", "expected"),
    [
        pytest.param(("-", "", ""), SBS_SET, SBS_SET, id="own_mark_without_example"),
        pytest.param(
            ("DHP 1", "", "own text"),
            SBS_SET,
            ("DHP 1", "", "own text"),
            id="own_example_without_sutta",
        ),
        pytest.param(
            ("DHP 1", "vagga", "a\nb"),
            SBS_SET,
            ("DHP 1", "vagga", "a<br>b"),
            id="own_set_comes_first",
        ),
        pytest.param(
            ("-", "x\ny", ""),
            ("", "", ""),
            ("-", "x<br>y", ""),
            id="no_example_anywhere",
        ),
    ],
)
def test_dps_row_takes_source_sutta_and_example_from_one_place(
    tmp_path: Path,
    own_set: tuple[str, str, str],
    sbs_set: tuple[str, str, str],
    expected: tuple[str, str, str],
) -> None:
    headword = DpdHeadword(
        **{column.name: "" for column in DpdHeadword.__table__.columns}
    )
    headword.id = 1
    headword.lemma_1 = "kamma"
    headword.source_1, headword.sutta_1, headword.example_1 = own_set
    sbs = SBS(**{column.name: "" for column in SBS.__table__.columns})
    sbs.class_anki = 1
    sbs.class_source, sbs.class_sutta, sbs.class_example = sbs_set
    headword.sbs = sbs

    anki_csv.deck_csvs(_csv_paths(tmp_path), [headword], [])

    [row] = _csv_lines(tmp_path / "anki_dps.csv")
    source_column_index = 30
    assert tuple(row[source_column_index : source_column_index + 3]) == expected


def _blank_headword(ru_meaning: str | None = None, **sbs_values: object) -> DpdHeadword:
    """A headword with empty text in every column, and a Russian row if `ru_meaning` is given."""
    headword = DpdHeadword(
        **{column.name: "" for column in DpdHeadword.__table__.columns}
    )
    headword.id = 1
    headword.lemma_1 = "kamma"
    headword.sbs = SBS(
        **{column.name: "" for column in SBS.__table__.columns} | sbs_values
    )
    if ru_meaning is not None:
        headword.ru = Russian(ru_meaning=ru_meaning, ru_meaning_lit="", ru_notes="")
    return headword


def _csv_lines(path: Path) -> list[list[str]]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.reader(f, delimiter="\t"))


def _csv_paths(tmp_path: Path) -> DPSPaths:
    paths = SimpleNamespace(
        anki_csvs_dir=tmp_path, sbs_anki_style_dir=tmp_path / "missing"
    )
    return cast(DPSPaths, paths)


def test_dps_has_words_with_only_a_dhp_example(tmp_path: Path) -> None:
    headword = _blank_headword(dhp_source="DHP1", dhp_example="mano")
    anki_csv.deck_csvs(_csv_paths(tmp_path), [headword], [])
    assert len(_csv_lines(tmp_path / "anki_dps.csv")) == 1


def test_native_has_words_with_only_a_dhp_example(tmp_path: Path) -> None:
    headword = _blank_headword("ум", dhp_source="DHP1", dhp_example="mano")
    anki_csv.native(_csv_paths(tmp_path), [headword])
    assert _csv_lines(tmp_path / "sbs_rus.csv") == [["1", "ум"]]


def test_native_writes_no_line_without_russian_text(tmp_path: Path) -> None:
    headwords = [
        _blank_headword("", class_anki=1),
        _blank_headword("дело", class_anki=1),
    ]
    anki_csv.native(_csv_paths(tmp_path), headwords)
    assert _csv_lines(tmp_path / "sbs_rus.csv") == [["1", "дело"]]


def test_class_ru_has_no_line_without_russian_text(tmp_path: Path) -> None:
    headwords = [
        _blank_headword("", class_anki=1),
        _blank_headword("дело", class_anki=1),
    ]
    anki_csv.deck_csvs(_csv_paths(tmp_path), headwords, [1])
    assert _csv_lines(tmp_path / "pali_class" / "class_ru.csv") == [["1", "дело"]]


def test_a_class_above_29_is_only_in_the_files_of_upcoming_classes(
    tmp_path: Path,
) -> None:
    headwords = [
        _blank_headword("дело", class_anki=30),
        _blank_headword("ум", class_anki=2),
        _blank_headword("тело", class_anki=1),
    ]
    anki_csv.deck_csvs(_csv_paths(tmp_path), headwords, [1, 2, 30])

    def classes_of(name: str) -> list[str]:
        return [row[2] for row in _csv_lines(tmp_path / "pali_class" / name)]

    assert classes_of("class_all.csv") == ["1", "2"]
    assert classes_of("classes/class_total.csv") == ["30", "2", "1"]
    assert classes_of("classes/class_upcoming.csv") == ["30"]
    assert classes_of("classes/class_30.csv") == ["30"]
    assert [row[1] for row in _csv_lines(tmp_path / "pali_class" / "class_ru.csv")] == [
        "тело",
        "ум",
    ]


def test_recalculation_of_sbs_index_raises_after_a_rollback() -> None:
    session = MagicMock()
    session.commit.side_effect = RuntimeError("database is locked")
    with pytest.raises(RuntimeError, match="database is locked"):
        recalculate_all_sbs_indices(session, [])
    session.rollback.assert_called_once()


@pytest.mark.parametrize("slug", ["roots_pali_class", "phonetic_changes_pali_class"])
def test_root_and_phonetic_decks_have_a_second_example(slug: str) -> None:
    headword = _blank_headword(
        class_example="evaṃ me sutaṃ",
        dhp_source="DHP1",
        dhp_sutta="yamakavaggo",
        dhp_example="manopubbaṅgamā dhammā",
    )
    values = _deck_values(slug, headword, "source_2", "sutta_2", "example_2")
    assert values == ["DHP1", "yamakavaggo", "manopubbaṅgamā dhammā"]


def test_only_the_sbs_csv_ends_with_the_chants_as_tags(tmp_path: Path) -> None:
    headword = _blank_headword(
        sbs_index=1, sbs_chant_pali_1="Ratana-sutta", sbs_chant_pali_2="Jaya Gāthā"
    )
    anki_csv.deck_csvs(_csv_paths(tmp_path), [headword], [])
    [sbs_row] = _csv_lines(tmp_path / "anki_sbs.csv")
    [dps_row] = _csv_lines(tmp_path / "anki_dps.csv")
    assert sbs_row[-1] == "Ratana-sutta Jaya-Gāthā"
    assert len(sbs_row) == len(anki_csv.deck_columns("SBS Pali-English Vocab"))
    assert len(dps_row) == len(anki_csv.deck_columns("Пали Словарь")) - 1


def test_dhp_csv_is_in_the_order_of_the_verses(tmp_path: Path) -> None:
    headwords = [_blank_headword(dhp_source=f"DHP{n}") for n in (10, 2, 1)]
    for headword, word_id in zip(headwords, (10, 2, 1), strict=True):
        headword.id = word_id
    anki_csv.deck_csvs(_csv_paths(tmp_path), headwords, [])
    rows = _csv_lines(tmp_path / "anki_dhp.csv")
    assert [row[0] for row in rows] == ["1", "2", "10"]


def test_main_recalculates_sbs_index_before_the_first_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(anki_csv, "get_db_session", MagicMock())
    monkeypatch.setattr(anki_csv, "DPSPaths", MagicMock())
    for name in (
        "recalculate_all_sbs_indices",
        "deck_csvs",
        "native",
        "common_roots",
    ):
        monkeypatch.setattr(
            anki_csv, name, lambda *_args, called=name: calls.append(called)
        )
    anki_csv.main()
    assert calls[0] == "recalculate_all_sbs_indices"
    assert len(calls) == 4
