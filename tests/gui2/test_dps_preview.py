"""The DPS preview shows the SBS page with the form's unsaved values, and writes nothing."""

import asyncio
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import gui2.dps_preview as dps_preview
from db.models import SBS, DpdHeadword, Russian
from gui2.dps_preview import dps_preview_and_confirm, render_dps_preview
from gui2.dps_view import DpsView

WORD_ID = 8
FORM: dict[str, str | None] = {
    "dps_id": str(WORD_ID),
    "dps_ru_meaning": "ззначение",
    "dps_ru_notes": "ззаметка\nвторая",
    "dps_sbs_notes": "zzsbsnotes",
    "dps_class_example": "zzclassexample",
    "dps_sbs_meaning": None,
}


@pytest.fixture
def db_session(monkeypatch: pytest.MonkeyPatch) -> Iterator[Session]:
    """The real db, opened read-only: a write raises."""
    if not Path("dpd.db").exists():
        pytest.skip("dpd.db is not built")
    monkeypatch.setattr("gui2.preview.make_all_tipitaka_word_set", set)
    engine = create_engine("sqlite:///file:dpd.db?mode=ro&uri=true")
    with Session(engine) as session:
        yield session
    engine.dispose()


def test_page_shows_the_unsaved_russian_and_sbs_values(db_session: Session) -> None:
    html = render_dps_preview(db_session, WORD_ID, FORM)

    assert "ззначение" in html
    assert "ззаметка<br>вторая" in html
    assert "zzsbsnotes" in html
    assert "zzclassexample" in html


def test_rendering_leaves_the_session_and_its_rows_alone(db_session: Session) -> None:
    ru = db_session.get(Russian, WORD_ID)
    assert ru is not None
    before = ru.ru_meaning

    render_dps_preview(db_session, WORD_ID, FORM)

    assert not db_session.new
    assert not db_session.dirty
    assert ru.ru_meaning == before


def test_an_expired_headword_is_not_shown_blank(db_session: Session) -> None:
    word = db_session.get(DpdHeadword, WORD_ID)
    assert word is not None
    fresh = render_dps_preview(db_session, WORD_ID, FORM)

    db_session.expire_all()

    assert render_dps_preview(db_session, WORD_ID, FORM) == fresh


def test_preview_values_are_the_values_a_save_writes(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    saved_ru, saved_sbs = Russian(id=WORD_ID), SBS(id=WORD_ID)
    monkeypatch.setattr("gui2.dps_view.fetch_ru", lambda *_: saved_ru)
    monkeypatch.setattr("gui2.dps_view.fetch_sbs", lambda *_: saved_sbs)
    view: Any = object.__new__(DpsView)
    view._db = SimpleNamespace(db_session=None)
    view.dps_fields = SimpleNamespace(fields=dict.fromkeys(FORM, True))
    view._get_current_field_values = lambda: FORM
    view._update_russian_table(WORD_ID)
    view._update_sbs_table(WORD_ID)

    ru = dps_preview._with_form_values(
        Russian, WORD_ID, None, FORM, dps_preview.RU_PREFIXES
    )
    sbs = dps_preview._with_form_values(
        SBS, WORD_ID, None, FORM, dps_preview.SBS_PREFIXES
    )

    for name in ("ru_meaning", "ru_notes"):
        assert getattr(ru, name) == getattr(saved_ru, name) == FORM[f"dps_{name}"]
    for name in ("sbs_notes", "class_example"):
        assert getattr(sbs, name) == getattr(saved_sbs, name) == FORM[f"dps_{name}"]
    assert sbs.sbs_meaning == saved_sbs.sbs_meaning == ""


def test_a_failed_preview_still_offers_save(monkeypatch: pytest.MonkeyPatch) -> None:
    shown: list[tuple[Any, ...]] = []

    async def show(*args: Any) -> None:
        shown.append(args)

    def broken(*_: Any) -> str:
        raise ValueError("no template")

    async def save() -> None: ...

    monkeypatch.setattr(dps_preview, "render_dps_preview", broken)
    monkeypatch.setattr(dps_preview, "show_preview_dialog", show)
    page: Any = object()

    asyncio.run(dps_preview_and_confirm(page, page, WORD_ID, FORM, save, lambda: None))

    assert len(shown) == 1
    _, url, on_save, _, note = shown[0]
    assert url is None
    assert on_save is save
    assert note == "Preview failed: no template"
