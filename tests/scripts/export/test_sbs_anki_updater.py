"""Tests for normalize_anki_text, _natural_sort_key, deck_selector and the notes of deleted headwords."""

from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock

import pytest

from db.models import DpdHeadword
from scripts.export import sbs_anki_updater
from scripts.export.sbs_anki_deck_config import DECKS
from scripts.export.sbs_anki_updater import (
    _natural_sort_key,
    deck_selector,
    normalize_anki_text,
    update_deck,
)


# ── normalize_anki_text ───────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "value, expected",
    [
        ("hello", "hello"),
        (None, ""),
        (42, "42"),
        ("", ""),
        ("  spaces  ", "  spaces  "),
        (3.14, "3.14"),
    ],
)
def test_normalize_anki_text(value: object, expected: str) -> None:
    assert normalize_anki_text(value) == expected


# ── _natural_sort_key ─────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "items, expected",
    [
        (["DHP10", "DHP2", "DHP1"], ["DHP1", "DHP2", "DHP10"]),
        (["source20", "source3", "source1"], ["source1", "source3", "source20"]),
        (["MN10", "MN2", "DN1"], ["DN1", "MN2", "MN10"]),
    ],
)
def test_natural_sort_key_ordering(items: list[str], expected: list[str]) -> None:
    assert sorted(items, key=_natural_sort_key) == expected


def test_natural_sort_key_empty_string() -> None:
    assert _natural_sort_key("") == [""]


# ── deck_selector helpers ─────────────────────────────────────────────────────


def _make_sbs(**kwargs: object) -> SimpleNamespace:
    defaults: dict[str, object] = dict(
        sbs_index=None,
        dhp_source=None,
        sbs_chant_pali_1=None,
        sbs_chant_pali_2=None,
        vib_source=None,
        class_anki=None,
        discourses_example=None,
        discourses_source=None,
        vib_example=None,
        pat_example=None,
        dhp_example=None,
    )
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


def _make_hw(
    *,
    sbs: SimpleNamespace | None = None,
    rt: object = None,
    phonetic: object = None,
) -> DpdHeadword:
    return cast(DpdHeadword, SimpleNamespace(sbs=sbs, rt=rt, phonetic=phonetic))


# ── deck_selector tests ───────────────────────────────────────────────────────


def test_deck_selector_no_sbs() -> None:
    assert deck_selector(_make_hw()) == []


def test_deck_selector_sbs_index() -> None:
    result = deck_selector(_make_hw(sbs=_make_sbs(sbs_index=1)))
    assert "SBS Pali-English Vocab" in result
    assert "Пали Словарь" in result


def test_deck_selector_dhp_source() -> None:
    result = deck_selector(_make_hw(sbs=_make_sbs(dhp_source="DHP1")))
    assert "Pali DHP vocab" in result


def test_deck_selector_chant_pali_1() -> None:
    result = deck_selector(
        _make_hw(sbs=_make_sbs(sbs_chant_pali_1="Karaṇīya-metta-sutta"))
    )
    assert "Pali Parittas" in result


def test_deck_selector_chant_pali_2() -> None:
    result = deck_selector(_make_hw(sbs=_make_sbs(sbs_chant_pali_2="Ratana-sutta")))
    assert "Pali Parittas" in result


def test_deck_selector_vib_source() -> None:
    result = deck_selector(_make_hw(sbs=_make_sbs(vib_source="Vib1")))
    assert "Pali Bhikkhu Vibhanga" in result


def test_deck_selector_class_anki_numbered() -> None:
    result = deck_selector(_make_hw(sbs=_make_sbs(class_anki=5)))
    assert "Vocab Pali Class::05.Class" in result
    assert "Пали Словарь" in result


def test_deck_selector_class_anki_out_of_range() -> None:
    result = deck_selector(_make_hw(sbs=_make_sbs(class_anki=30)))
    assert "Vocab Pali Class" in result
    assert "Vocab Pali Class::30.Class" not in result


def test_deck_selector_class_anki_with_rt() -> None:
    result = deck_selector(_make_hw(sbs=_make_sbs(class_anki=3), rt=object()))
    assert "Roots Pali Class" in result


def test_deck_selector_class_anki_with_phonetic() -> None:
    result = deck_selector(_make_hw(sbs=_make_sbs(class_anki=3), phonetic="some"))
    assert "Phonetic Changes Pali Class" in result


def test_deck_selector_discourses_no_source() -> None:
    result = deck_selector(_make_hw(sbs=_make_sbs(discourses_example="text")))
    assert "Suttas Advanced Pali Class" in result


def test_deck_selector_no_duplicates() -> None:
    result = deck_selector(
        _make_hw(
            sbs=_make_sbs(sbs_index=1, class_anki=5, dhp_source="DHP1"),
            rt=object(),
            phonetic="p",
        )
    )
    assert len(result) == len(set(result))


# ── update_deck tests ─────────────────────────────────────────────────────────


def test_moved_card_starts_again_with_no_lapses() -> None:
    target = DECKS[0]
    card = SimpleNamespace(did=1, queue=2, lapses=3, due=50)
    updated_cards: list[SimpleNamespace] = []
    col: Any = SimpleNamespace(update_card=updated_cards.append)
    note: Any = SimpleNamespace(mid=10, fields=[])

    moved = update_deck(
        col,
        note,
        _make_hw(),
        target.deck_name,
        {"deck": "Old Deck", "cards": [card]},
        {target.deck_name: 2},
        {target.model_name: 10},
    )

    assert moved is True
    assert updated_cards == [card]
    assert (card.did, card.queue, card.lapses, card.due) == (2, 0, 0, 0)


# ── notes of deleted headwords ────────────────────────────────────────────────


def _run_with_notes(
    monkeypatch: pytest.MonkeyPatch, notes: dict[str, list[str]]
) -> tuple[bool, MagicMock, MagicMock]:
    """Run the pipeline on a database with word 1 only and the notes {id: [deck names]}."""
    data_dict = {
        dpd_id: [
            {
                "note": SimpleNamespace(id=f"{dpd_id} {deck}", fields=[dpd_id, "x"]),
                "deck": deck,
            }
            for deck in decks
        ]
        for dpd_id, decks in notes.items()
    }
    col, update_from_db = MagicMock(), MagicMock()
    session = MagicMock()
    session.query().options().all.return_value = [DpdHeadword(id=1)]
    for name, value in {
        "get_db_session": lambda _path: session,
        "recalculate_all_sbs_indices": MagicMock(),
        "find_source_problems": lambda _db, _dir: [],
        "backup_anki_db": lambda: True,
        "setup_anki_updater": lambda _decks: (col, data_dict, [], {}, {}),
        "update_from_db": update_from_db,
        "update_from_csv": lambda *_args, **_kwargs: set(),
        "reorder_all_decks": MagicMock(),
    }.items():
        monkeypatch.setattr(sbs_anki_updater, name, value)
    return sbs_anki_updater.run_pipeline(), col, update_from_db


def test_note_of_a_deleted_headword_is_deleted(monkeypatch: pytest.MonkeyPatch) -> None:
    notes = {"1": ["Пали Словарь"], "2": ["Vocab Pali Class::02.Class"]}
    ok, col, update_from_db = _run_with_notes(monkeypatch, notes)
    assert ok
    col.remove_notes.assert_called_once_with(["2 Vocab Pali Class::02.Class"])
    update_from_db.assert_called_once()


def test_grammar_note_with_a_foreign_id_stays(monkeypatch: pytest.MonkeyPatch) -> None:
    notes = {"350": ["Grammar Pali Class::02.Class: a-masc", "Пали Словарь"]}
    ok, col, _ = _run_with_notes(monkeypatch, notes)
    assert ok
    col.remove_notes.assert_called_once_with(["350 Пали Словарь"])


def test_too_many_leftover_notes_stop_the_update(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    limit = sbs_anki_updater.MAX_LEFTOVER_NOTES
    notes = {str(number): ["Пали Словарь"] for number in range(2, limit + 3)}
    assert len(notes) == limit + 1
    ok, col, update_from_db = _run_with_notes(monkeypatch, notes)
    assert not ok
    col.remove_notes.assert_not_called()
    update_from_db.assert_not_called()
    col.close.assert_called_once()
