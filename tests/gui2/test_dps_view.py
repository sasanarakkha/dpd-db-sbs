"""Clear All and Update DB in the DPS tab keep a filter other than "all" working.
Update DB writes only after Save in the preview dialog."""

import asyncio
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import flet as ft
import pytest

from gui2.dps_fields import DpsFields
from gui2.dps_fields_lists import ALL_DPS, CLASS_FIELDS, VIB_FIELDS
from gui2.dps_view import DpsView

FILTERS: list[tuple[str, list[str]]] = [
    ("all", ALL_DPS),
    ("vib", VIB_FIELDS),
    ("class", CLASS_FIELDS),
]


def _fresh_fields() -> DpsFields:
    """DpsFields without its __init__ (spell checker, TSV files), every row shown."""
    fields = object.__new__(DpsFields)
    fields.field_rows = {name: ft.Row(visible=True) for name in ALL_DPS}
    fields.fields = {"dps_id": ft.TextField(value="1")}
    return fields


@pytest.fixture
def view(monkeypatch: pytest.MonkeyPatch) -> Any:
    """The view without its __init__ (flet.Page + live dpd.db). Every message it
    shows is kept in `messages`."""
    view: Any = object.__new__(DpsView)
    view._page = MagicMock()
    view._db = MagicMock()
    view.dps_history_manager = MagicMock()
    view.headword = SimpleNamespace(id=1, lemma_1="kata 1")
    view.tests_passed = True
    view._top_section = ft.Container()
    view._bottom_section = ft.Container()
    view._enter_id_or_lemma_field = ft.TextField(value="1")
    view._filter_radios = ft.RadioGroup(content=ft.Row([]), value="all")
    view.dps_fields = _fresh_fields()

    def build_middle_section() -> ft.Column:
        view.dps_fields = _fresh_fields()
        return ft.Column()

    view.messages = []
    view.update_message = view.messages.append
    view._build_middle_section = build_middle_section
    view._update_history_dropdown = MagicMock()
    view._update_russian_table = MagicMock()
    view._update_sbs_table = MagicMock()
    view._get_current_field_values = MagicMock(return_value={})
    view._preview_open = False
    # each preview dialog that opens: its Save and Cancel handlers
    view.dialogs = []

    async def preview(*args: Any) -> None:
        view.dialogs.append((args[4], args[5]))

    monkeypatch.setattr("gui2.dps_view.dps_preview_and_confirm", preview)
    return view


def _visible(view: Any) -> set[str]:
    return {name for name, row in view.dps_fields.field_rows.items() if row.visible}


@pytest.mark.parametrize(("filter_type", "shown"), FILTERS)
def test_clear_all_keeps_the_filter(
    view: Any, filter_type: str, shown: list[str]
) -> None:
    view._filter_radios.value = filter_type

    view._click_clear_all()

    assert _visible(view) == set(shown) & set(ALL_DPS)
    assert view._enter_id_or_lemma_field.value == ""
    assert view.messages == ["Fields cleared."]


@pytest.mark.parametrize("filter_type", ["vib", "class"])
def test_update_db_reports_no_error_with_a_filter_on(
    view: Any, filter_type: str
) -> None:
    view._filter_radios.value = filter_type

    asyncio.run(view._click_update_db(MagicMock()))
    save, _ = view.dialogs[0]
    asyncio.run(save())

    view._db.db_session.commit.assert_called_once()
    view._db.db_session.rollback.assert_not_called()
    assert view.messages == [
        "Updating DB...",
        "SBS and Russian tables updated",
        "Fields cleared.",
    ]


def test_update_db_writes_nothing_before_save_or_after_cancel(view: Any) -> None:
    asyncio.run(view._click_update_db(MagicMock()))
    _, cancel = view.dialogs[0]
    cancel()

    view._update_russian_table.assert_not_called()
    view._update_sbs_table.assert_not_called()
    view._db.db_session.commit.assert_not_called()
    assert view.tests_passed
    assert view.messages == []

    # the form is free again: the next click opens a new preview
    asyncio.run(view._click_update_db(MagicMock()))
    assert len(view.dialogs) == 2


def test_a_second_click_opens_no_second_preview(view: Any) -> None:
    asyncio.run(view._click_update_db(MagicMock()))
    asyncio.run(view._click_update_db(MagicMock()))

    assert len(view.dialogs) == 1


def test_update_db_needs_passed_tests(view: Any) -> None:
    view.tests_passed = False

    asyncio.run(view._click_update_db(MagicMock()))

    assert view.dialogs == []
    assert view.messages == ["tests first"]
