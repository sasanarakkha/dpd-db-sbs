"""Tests for dps_anki_updater.py — pure logic functions."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from scripts.export import dps_anki_updater
from scripts.export.dps_anki_updater import deck_selector, make_search_query


class FakeSBS:
    """Minimal stand-in for db.models.SBS — only exposes the attrs deck_selector reads."""

    def __init__(self) -> None:
        self.sbs_chapter_1: str | None = None
        self.sbs_chapter_2: str | None = None
        self.dhp_example: str | None = None
        self.pat_example: str | None = None
        self.vib_example: str | None = None
        self.class_anki: str | None = None
        self.discourses_example: str | None = None


class FakeHeadword:
    """Minimal stand-in for db.models.DpdHeadword — only exposes the attrs deck_selector reads."""

    def __init__(self) -> None:
        self.sbs: FakeSBS | None = None


def test_make_search_query_single_deck() -> None:
    assert make_search_query(["Pali"]) == 'deck:"Pali"'


def test_make_search_query_multiple_decks() -> None:
    assert make_search_query(["Pali", "SBS"]) == 'deck:"Pali" or deck:"SBS"'


def test_deck_selector_returns_pali_when_sbs_chapter_1() -> None:
    i = FakeHeadword()
    i.sbs = FakeSBS()
    i.sbs.sbs_chapter_1 = "Chapter 1"
    assert deck_selector(i) == "Pali"


def test_deck_selector_returns_pali_when_sbs_chapter_2() -> None:
    i = FakeHeadword()
    i.sbs = FakeSBS()
    i.sbs.sbs_chapter_2 = "Chapter 2"
    assert deck_selector(i) == "Pali"


def test_deck_selector_returns_pali_when_dhp_example() -> None:
    i = FakeHeadword()
    i.sbs = FakeSBS()
    i.sbs.dhp_example = "DHP ex"
    assert deck_selector(i) == "Pali"


def test_deck_selector_returns_pali_when_pat_example() -> None:
    i = FakeHeadword()
    i.sbs = FakeSBS()
    i.sbs.pat_example = "PAT ex"
    assert deck_selector(i) == "Pali"


def test_deck_selector_returns_pali_when_vib_example() -> None:
    i = FakeHeadword()
    i.sbs = FakeSBS()
    i.sbs.vib_example = "VIB ex"
    assert deck_selector(i) == "Pali"


def test_deck_selector_returns_pali_when_class_anki() -> None:
    i = FakeHeadword()
    i.sbs = FakeSBS()
    i.sbs.class_anki = "Class"
    assert deck_selector(i) == "Pali"


def test_deck_selector_returns_pali_when_discourses_example() -> None:
    i = FakeHeadword()
    i.sbs = FakeSBS()
    i.sbs.discourses_example = "Disc ex"
    assert deck_selector(i) == "Pali"


def test_deck_selector_returns_none_when_no_sbs() -> None:
    i = FakeHeadword()
    i.sbs = None
    assert deck_selector(i) is None


def test_deck_selector_returns_none_when_sbs_has_no_content() -> None:
    i = FakeHeadword()
    i.sbs = FakeSBS()
    assert deck_selector(i) is None


def test_word_with_a_note_but_no_deck_is_counted_as_deleted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    summary: dict[str, int] = {}
    monkeypatch.setattr(
        dps_anki_updater.pr,
        "summary",
        lambda name, count: summary.update({name: count}),
    )
    words = [SimpleNamespace(id=7, sbs=None), SimpleNamespace(id=8, sbs=None)]

    # the collection is None: counting must not touch it
    dps_anki_updater.update_from_db(
        words, None, {"7": {"nid": 1}}, {}, {}, "12-27", False
    )

    assert summary == {"added": 0, "updated": 0, "changed deck": 0, "deleted": 1}


def test_changing_deck_resets_the_lapses() -> None:
    card = SimpleNamespace(did=1, queue=2, lapses=5, due=100)
    note = SimpleNamespace(mid=1)
    col = SimpleNamespace(update_note=lambda n: None, update_card=lambda c: None)
    word = FakeHeadword()
    word.sbs = FakeSBS()
    word.sbs.class_anki = "Class"

    moved = dps_anki_updater.update_deck(
        col,
        note,
        word,
        {"did": 1, "card": card},
        {1: "Old", "Pali": 2},
        {"Pali": 7},
    )

    assert moved
    assert card.lapses == 0
