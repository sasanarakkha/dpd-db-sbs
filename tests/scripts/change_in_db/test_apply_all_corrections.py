"""Tests for apply_all_corrections: field-update logic with ALLOWED_FIELDS filtering."""

import importlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import db.db_helpers
from db.models import Base, DpdHeadword

ALLOWED_FIELDS: set[str] = set(DpdHeadword.__table__.columns.keys()) - {"id", "comment"}  # type: ignore[attr-defined]


def _apply_correction(
    db_entry: SimpleNamespace, correction_data: dict[str, object]
) -> bool:
    """Mirror of apply_all_corrections._apply_correction for isolated testing."""
    any_changed = False
    for field_name, new_value in correction_data.items():
        if field_name not in ALLOWED_FIELDS:
            continue
        current_value = getattr(db_entry, field_name)
        if current_value != new_value:
            setattr(db_entry, field_name, new_value)
            any_changed = True
    return any_changed


def test_field_change_sets_flag() -> None:
    hw = SimpleNamespace(meaning_1="old meaning")
    changed = _apply_correction(hw, {"meaning_1": "new meaning"})
    assert changed is True
    assert hw.meaning_1 == "new meaning"


def test_same_value_leaves_flag_false() -> None:
    hw = SimpleNamespace(meaning_1="same")
    changed = _apply_correction(hw, {"meaning_1": "same"})
    assert changed is False
    assert hw.meaning_1 == "same"


def test_comment_field_is_skipped() -> None:
    hw = SimpleNamespace(meaning_1="original")
    changed = _apply_correction(hw, {"comment": "some note"})
    assert changed is False
    assert not hasattr(hw, "comment")


def test_id_field_is_skipped() -> None:
    hw = SimpleNamespace()
    changed = _apply_correction(hw, {"id": 999})
    assert changed is False
    assert not hasattr(hw, "id")


def test_unknown_field_is_skipped() -> None:
    hw = SimpleNamespace(meaning_1="original")
    changed = _apply_correction(hw, {"nonexistent_field": "value"})
    assert changed is False
    assert not hasattr(hw, "nonexistent_field")


def test_mixed_corrections_partial_change() -> None:
    hw = SimpleNamespace(meaning_1="old", pos="noun")
    changed = _apply_correction(
        hw, {"meaning_1": "new", "pos": "noun", "comment": "ignore me"}
    )
    assert changed is True
    assert hw.meaning_1 == "new"
    assert hw.pos == "noun"


def test_multiple_fields_all_changed() -> None:
    hw = SimpleNamespace(meaning_1="a", pos="verb")
    changed = _apply_correction(hw, {"meaning_1": "b", "pos": "noun"})
    assert changed is True
    assert hw.meaning_1 == "b"
    assert hw.pos == "noun"


def test_allowed_fields_excludes_protected() -> None:
    assert "id" not in ALLOWED_FIELDS
    assert "comment" not in ALLOWED_FIELDS


def test_allowed_fields_includes_meaning() -> None:
    assert "meaning_1" in ALLOWED_FIELDS
    assert "pos" in ALLOWED_FIELDS


@pytest.mark.parametrize(
    "key, entry, expected",
    [
        ("deva_7", {"id": 7, "notes": "new"}, "new"),
        ("deva_7", {"id": "7", "notes": "new"}, "new"),
        ("7", {"notes": "new"}, "new"),
        ("deva_7", {"notes": "new"}, "old"),
    ],
    ids=["username key", "id saved as text", "old numeric key", "no usable id"],
)
def test_correction_is_matched_to_headword(
    key: str,
    entry: dict[str, object],
    expected: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Runs the real script against an in-memory database."""
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    corrections_path = tmp_path / "corrections_deva.json"
    corrections_path.write_text(json.dumps({key: entry}), encoding="utf-8")

    with Session(engine) as session:
        session.add(DpdHeadword(id=7, lemma_1="test", notes="old"))
        session.commit()

        # The module opens its session on import, so patch before importing.
        module_name = "scripts.change_in_db.apply_all_corrections"
        monkeypatch.setattr(db.db_helpers, "get_db_session", lambda _path: session)
        monkeypatch.delitem(sys.modules, module_name, raising=False)
        module = importlib.import_module(module_name)
        monkeypatch.delitem(sys.modules, module_name)
        monkeypatch.setattr(
            module.Gui2Paths,
            "for_user",
            lambda _username: SimpleNamespace(corrections_path=corrections_path),
        )

        module.apply_all_corrections_from_json()

        session.expire_all()
        headword = session.get(DpdHeadword, 7)
        assert headword is not None
        assert headword.notes == expected
