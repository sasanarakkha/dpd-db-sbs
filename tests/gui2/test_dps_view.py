"""Clear All and Update DB in the DPS tab keep a filter other than "all" working.
Update DB writes only after Save in the preview dialog, and only what was tested."""

import asyncio
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import flet as ft
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import gui2.dps_preview as dps_preview
from db.models import SBS, Base, DpdHeadword, Russian
from gui2.dps_example_field import DpsExampleField
from gui2.dps_example_stash_manager import DpsExampleStashManager
from gui2.dps_field_mapping import dps_field_mapping
from gui2.dps_fields import DpsFields
from gui2.dps_fields_lists import (
    ALL_DPS,
    CLASS_FIELDS,
    READ_ONLY_DPS,
    RU_PREFIXES,
    SBS_PREFIXES,
    VIB_FIELDS,
)
from gui2.dps_test_manager import DpsTestManager
from gui2.dps_view import DpsView
from gui2.example_stash_manager import ExampleStashManager
from gui2.paths import Gui2Paths
from tools.cst_source.models import CstSourceSuttaExample
from tools.fork_tsv import read_tsv, write_tsv
from tools.paths_dps import DPSPaths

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
    view._tested_values = {}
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


@pytest.mark.parametrize(("filter_type", "shown"), FILTERS)
def test_loading_a_word_leaves_no_text_from_the_word_before(
    view: Any,
    monkeypatch: pytest.MonkeyPatch,
    filter_type: str,
    shown: list[str],
) -> None:
    def build_middle_section() -> ft.Column:
        fields: Any = _fresh_fields()
        fields.view = SimpleNamespace(page=MagicMock())
        fields.fields = {name: ft.TextField(value="") for name in ALL_DPS}
        view.dps_fields = fields
        return ft.Column()

    view._build_middle_section = build_middle_section
    view._filter_radios.value = filter_type
    build_middle_section()

    words = {
        number: DpdHeadword(
            id=number, lemma_1=lemma, pos="masc", grammar="masc", meaning_1="meaning"
        )
        for number, lemma in ((1, "kata 1"), (2, "kata 2"))
    }
    monkeypatch.setattr(
        "gui2.dps_view.fetch_ru",
        lambda _session, number: (
            Russian(id=1, ru_meaning="старое значение") if number == 1 else None
        ),
    )
    monkeypatch.setattr(
        "gui2.dps_view.fetch_sbs",
        lambda _session, number: (
            SBS(id=1, sbs_notes="old note") if number == 1 else None
        ),
    )
    view._db.get_headword_by_id_or_lemma = lambda text: words[int(text)]

    view._click_edit_headword(MagicMock())
    assert view.dps_fields.fields["dps_ru_meaning"].value == "старое значение"
    assert view.dps_fields.fields["dps_sbs_notes"].value == "old note"

    view._enter_id_or_lemma_field.value = "2"
    view._click_edit_headword(MagicMock())

    assert view.dps_fields.fields["dps_ru_meaning"].value == ""
    assert view.dps_fields.fields["dps_sbs_notes"].value == ""
    assert view.dps_fields.fields["dps_lemma_1"].value == "kata 2"
    assert _visible(view) == set(shown) & set(ALL_DPS)
    assert view._enter_id_or_lemma_field.value == "2"
    assert view.messages[-1] == "Loaded kata 2"


# --- What a save writes ---


@pytest.fixture
def session() -> Iterator[Session]:
    """Words 1 to 6 in an in-memory db, without Russian or SBS rows."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all(DpdHeadword(id=i, lemma_1=f"kata {i}") for i in range(1, 7))
        session.commit()
        yield session
    engine.dispose()


def _saving_view(session: Session, form: dict[str, str | None]) -> Any:
    """A view whose form holds these values and whose save methods are the real ones."""
    view: Any = object.__new__(DpsView)
    view._db = SimpleNamespace(db_session=session)
    view.dps_fields = SimpleNamespace(fields=dict.fromkeys(form))
    view._get_current_field_values = lambda: form
    view.messages = []
    view.update_message = view.messages.append
    return view


def test_every_table_field_is_saved_or_named_read_only() -> None:
    columns = set(SBS.__table__.columns.keys()) | set(Russian.__table__.columns.keys())
    in_a_table = {name for name in ALL_DPS if name.removeprefix("dps_") in columns}
    saved = {
        name
        for name in in_a_table
        if name.removeprefix("dps_").startswith(RU_PREFIXES + SBS_PREFIXES)
    }

    assert in_a_table - saved == set(READ_ONLY_DPS)


def test_the_extra_example_is_saved(session: Session) -> None:
    form: dict[str, str | None] = {
        "dps_extra_source": "SN1.1",
        "dps_extra_sutta": "oghataraṇasuttaṃ",
        "dps_extra_example": "evaṃ me sutaṃ",
    }

    _saving_view(session, form)._update_sbs_table(1)
    session.commit()

    row = session.get(SBS, 1)
    assert row is not None
    assert row.extra_source == "SN1.1"
    assert row.extra_sutta == "oghataraṇasuttaṃ"
    assert row.extra_example == "evaṃ me sutaṃ"


def test_a_word_without_values_gets_no_rows(session: Session) -> None:
    form = dict.fromkeys(ALL_DPS) | {"dps_id": "1", "dps_lemma_1": "kata 1"}
    view = _saving_view(session, form)

    view._update_russian_table(1)
    view._update_sbs_table(1)
    session.commit()

    assert session.query(Russian).count() == 0
    assert session.query(SBS).count() == 0


def test_an_existing_row_can_still_be_emptied(session: Session) -> None:
    session.add_all([Russian(id=1, ru_notes="old"), SBS(id=1, sbs_notes="old")])
    session.commit()
    view = _saving_view(session, {"dps_ru_notes": None, "dps_sbs_notes": None})

    view._update_russian_table(1)
    view._update_sbs_table(1)
    session.commit()

    ru, sbs = session.get(Russian, 1), session.get(SBS, 1)
    assert ru is not None
    assert sbs is not None
    assert (ru.ru_notes, sbs.sbs_notes) == ("", "")


# --- Class translations ---

CLASS_FORM: dict[str, str | None] = {
    "dps_class_example": "<b>so</b> gacchati",
    "dps_class_example_translation": "he goes",
}


def _add_class_rows(session: Session) -> None:
    """Word 1 is edited. 2 has its sentence with other bold; 3 has another sentence;
    4 has the sentence with another translation."""
    session.add_all(
        SBS(id=number, class_example=example, class_example_translation=translation)
        for number, example, translation in (
            (1, "<b>so</b> gacchati", "it goes"),
            (2, "so <b>gacchati</b>", "it goes"),
            (3, "taṃ <b>yāti</b>", "it goes"),
            (4, "so <b>gacchati</b>", "he is going"),
        )
    )
    session.commit()


def test_a_class_translation_changes_only_rows_with_the_same_sentence(
    session: Session,
) -> None:
    _add_class_rows(session)

    _saving_view(session, CLASS_FORM)._update_sbs_table(1)
    session.commit()

    translations = {
        row.id: row.class_example_translation for row in session.query(SBS).all()
    }
    assert translations == {1: "he goes", 2: "he goes", 3: "it goes", 4: "he is going"}


@pytest.mark.parametrize(
    ("translation", "told"), [("he goes", True), ("it goes", False)]
)
def test_the_preview_tells_how_many_other_rows_change(
    session: Session,
    monkeypatch: pytest.MonkeyPatch,
    translation: str,
    told: bool,
) -> None:
    _add_class_rows(session)
    notes: list[str] = []

    async def show(*args: Any) -> None:
        notes.append(args[4])

    async def opened(*_: Any) -> str:
        return "url"

    async def save() -> None: ...

    monkeypatch.setattr(dps_preview, "render_dps_preview", lambda *_: "")
    monkeypatch.setattr(dps_preview, "write_preview", lambda *_: Path("x"))
    monkeypatch.setattr(dps_preview, "open_preview", opened)
    monkeypatch.setattr(dps_preview, "show_preview_dialog", show)
    form = CLASS_FORM | {"dps_class_example_translation": translation}
    page: Any = object()

    asyncio.run(
        dps_preview.dps_preview_and_confirm(page, session, 1, form, save, lambda: None)
    )

    assert ("Other words with the same sentence: 1" in notes[0]) is told


# --- Next Note ---


def test_next_note_skips_an_empty_index(session: Session) -> None:
    session.add_all(Russian(id=i, ru_notes="[пер. ИИ] x") for i in range(1, 6))
    rows: list[Any] = [SBS(id=i) for i in range(1, 6)]
    # "", 0 and None do not count; a vibhaṅga example and a real index do
    rows[0].sbs_index = ""
    rows[1].sbs_index = 0
    rows[2].sbs_index = None
    rows[3].sbs_index, rows[3].vib_example = "", "yo pana bhikkhu"
    rows[4].sbs_index = 12
    session.add_all(rows)
    session.commit()

    assert _saving_view(session, {})._get_next_note_ru() == (4, 2)


def test_next_note_finds_nothing_when_only_empty_indexes_are_left(
    session: Session,
) -> None:
    session.add_all([Russian(id=1, ru_notes="[пер. ИИ] x"), SBS(id=1)])
    session.commit()

    assert _saving_view(session, {})._get_next_note_ru() == (None, 0)


# --- Stash ---


@pytest.fixture
def stashes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[DpsExampleStashManager, ExampleStashManager]:
    """The stash of the DPS tab and the one of Pass2Add, for a named user."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("gui2.dps_fields.RuSpellChecker", MagicMock)
    monkeypatch.setattr(DpsFields, "_load_sbs_index", lambda _: None)
    monkeypatch.setattr(DpsFields, "_build_fields", lambda _: None)
    dps_view: Any = SimpleNamespace(dpspth=DPSPaths())
    toolkit: Any = SimpleNamespace(paths=Gui2Paths.for_user("deva"))
    toolkit.example_stash_manager = ExampleStashManager(toolkit)
    dps = DpsFields(dps_view, MagicMock(), toolkit).shared_stash_manager
    return dps, toolkit.example_stash_manager


Stashes = tuple[DpsExampleStashManager, ExampleStashManager]


def test_an_example_goes_through_the_stash_both_ways(stashes: Stashes) -> None:
    dps, pass2add = stashes

    dps.stash_shared_example({"source": "SN1.1", "sutta": "a", "example": "<b>x</b>"})
    assert pass2add.reload_shared_example() == ("SN1.1", "a", "x")

    pass2add.stash_shared_example("DN1", "b", "y")
    assert dps.reload_shared_example() == {
        "source": "DN1",
        "sutta": "b",
        "example": "y",
    }


def test_a_dps_stash_keeps_its_own_fields(stashes: Stashes) -> None:
    dps, _ = stashes
    fields = {"source": "SN1.1", "example": "x", "translation": "t"}

    dps.stash_shared_example(dict(fields))

    assert dps.reload_shared_example() == fields


def test_a_pass2add_save_leaves_the_last_dps_example_alone(stashes: Stashes) -> None:
    dps, pass2add = stashes
    dps.last_example = {"source": "SN1.1", "chapter": "Homage"}

    pass2add.last_example = ("DN1", "sutta", "example")

    assert dps.last_example == {"source": "SN1.1", "chapter": "Homage"}


def test_a_stash_that_cannot_be_written_is_only_printed(tmp_path: Path) -> None:
    (tmp_path / "file").write_text("", encoding="utf-8")
    manager = DpsExampleStashManager(stash_path=tmp_path / "file" / "stash.json")

    manager.stash("class", {"example": "eko"})

    assert manager.stash_data["class"] == {"example": "eko"}


def test_a_failed_stash_write_keeps_the_old_file(tmp_path: Path) -> None:
    path = tmp_path / "stash.json"
    DpsExampleStashManager(stash_path=path).last_example = {"example": "old"}

    broken: Any = {"example": "new", "chapter": object()}  # stops the write halfway
    with pytest.raises(TypeError):
        DpsExampleStashManager(stash_path=path).last_example = broken

    assert DpsExampleStashManager(stash_path=path).last_example == {"example": "old"}
    assert [file.name for file in tmp_path.iterdir()] == ["stash.json"]


# --- Tests that must pass before a save ---

TESTS_TSV = Path("db_tests/dps_internal_tests.tsv")


def _test_manager(tests_path: Path) -> DpsTestManager:
    manager = object.__new__(DpsTestManager)
    manager.tests_path = tests_path
    manager.fieldnames = []
    manager.current_tests = []
    return manager


@pytest.mark.parametrize("content", [None, "", "header only", "wrong\tcolumns\na\tb\n"])
def test_unreadable_or_missing_tests_do_not_pass(
    view: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str | None
) -> None:
    monkeypatch.setattr(DpsView, "page", MagicMock())
    path = tmp_path / "tests.tsv"
    if content == "header only":
        content = TESTS_TSV.read_text(encoding="utf-8").splitlines()[0]
    if content is not None:
        path.write_text(content, encoding="utf-8")

    _test_manager(path).run_all_tests(view, {"dps_id": "1"})

    assert not view.tests_passed
    assert view.messages[-1].startswith("Tests not run: ")


def test_readable_tests_still_load() -> None:
    manager = _test_manager(TESTS_TSV)

    assert manager.load_tests()
    assert manager.load_error == ""


@pytest.mark.parametrize("cut", ["between cells", "inside the last cell"])
def test_a_cut_off_last_row_is_reported(tmp_path: Path, cut: str) -> None:
    content = TESTS_TSV.read_bytes().rstrip()
    path = tmp_path / "tests.tsv"
    path.write_bytes(
        content[: content.rindex(b"\t")] if cut == "between cells" else content[:-1]
    )
    manager = _test_manager(path)

    assert manager.load_tests() == []
    assert manager.load_error.startswith("cannot read tests.tsv: ")


@pytest.mark.parametrize("damaged", ["[1, 2", "5"])
def test_damaged_exceptions_are_reported(tmp_path: Path, damaged: str) -> None:
    path = tmp_path / "tests.tsv"
    rows = read_tsv(TESTS_TSV)
    rows[1][rows[0].index("exceptions")] = damaged
    write_tsv(path, rows)
    manager = _test_manager(path)

    assert manager.load_tests() == []
    assert "line 2 has damaged exceptions" in manager.load_error


def test_a_failed_write_keeps_the_old_tests(tmp_path: Path) -> None:
    path = tmp_path / "tests.tsv"
    path.write_bytes(TESTS_TSV.read_bytes())
    manager = _test_manager(path)
    manager.load_tests()

    class Broken:
        def __str__(self) -> str:
            raise ValueError("stops the write halfway")

    broken: Any = Broken()
    manager.current_tests[-1].iterations = broken

    assert not manager.save_tests()
    assert path.read_bytes() == TESTS_TSV.read_bytes()


def test_saving_unchanged_tests_changes_nothing(tmp_path: Path) -> None:
    path = tmp_path / "tests.tsv"
    path.write_bytes(TESTS_TSV.read_bytes())
    manager = _test_manager(path)
    manager.load_tests()

    assert manager.save_tests()
    assert path.read_bytes() == TESTS_TSV.read_bytes()


def test_an_exception_that_cannot_be_saved_is_reported(tmp_path: Path) -> None:
    path = tmp_path / "tests.tsv"
    path.write_bytes(TESTS_TSV.read_bytes())
    manager = _test_manager(path)
    name = manager.load_tests()[0].test_name

    manager.tests_path = tmp_path / "no_such_folder" / "tests.tsv"
    assert not manager.add_exception(name, 999_999)
    # a second click must not find the unsaved exception and call it saved
    assert not manager.add_exception(name, 999_999)

    manager.tests_path = path
    assert manager.add_exception(name, 999_999)
    assert 999_999 in manager.load_tests()[0].exceptions


def test_an_exception_reaches_every_test_of_the_name(tmp_path: Path) -> None:
    path = tmp_path / "tests.tsv"
    path.write_bytes(TESTS_TSV.read_bytes())
    manager = _test_manager(path)
    manager.load_tests()

    assert manager.add_exception("dhp_example space comma", 999_999)
    named = [t for t in manager.load_tests() if 999_999 in t.exceptions]
    assert [t.test_name for t in named] == ["dhp_example space comma"] * 2


def test_an_edit_after_the_tests_needs_new_tests(view: Any) -> None:
    view.dps_test_manager = SimpleNamespace(run_all_tests=lambda *_: None)
    view._get_current_field_values.return_value = {"dps_id": "1", "dps_ru_meaning": "a"}
    view._click_run_tests(MagicMock())

    view._get_current_field_values.return_value = {"dps_id": "1", "dps_ru_meaning": "b"}
    asyncio.run(view._click_update_db(MagicMock()))
    assert view.dialogs == []
    assert view.messages[-1] == "tests first"

    view._get_current_field_values.return_value = {"dps_id": "1", "dps_ru_meaning": "a"}
    asyncio.run(view._click_update_db(MagicMock()))
    assert len(view.dialogs) == 1


def test_an_edit_while_the_preview_opens_is_not_saved(view: Any) -> None:
    asyncio.run(view._click_update_db(MagicMock()))
    save, _ = view.dialogs[0]

    # the form can still be used until the browser has opened
    view._get_current_field_values.return_value = {"dps_id": "2"}
    asyncio.run(save())

    view._update_russian_table.assert_not_called()
    view._update_sbs_table.assert_not_called()
    view._db.db_session.commit.assert_not_called()
    assert view.messages == ["Not saved: the form changed after the preview"]
    assert not view._preview_open


def test_the_word_id_cannot_be_edited() -> None:
    assert dps_field_mapping["dps_id"]["params"].get("read_only") is True


# --- The example field ---


@pytest.fixture
def example_field(tmp_path: Path) -> DpsExampleField:
    toolkit: Any = MagicMock()
    stash = DpsExampleStashManager(stash_path=tmp_path / "stash.json")
    return DpsExampleField(
        MagicMock(), "dps_sbs_example_1", MagicMock(), toolkit, stash_manager=stash
    )


def test_ok_with_no_example_chosen_keeps_the_dialog_open(
    example_field: DpsExampleField,
) -> None:
    example_field.choose_example_dialog = ft.AlertDialog(open=True)
    event: Any = None

    example_field.click_choose_example_ok(event)

    assert example_field.choose_example_dialog.open


def test_the_tool_rows_wrap_and_enter_keeps_the_bold_field(
    example_field: DpsExampleField,
) -> None:
    assert example_field._search_row.wrap
    assert example_field._actions_row.wrap
    assert example_field.bold_field.shift_enter
    assert example_field.bold_field.max_lines == 1


def test_a_second_search_forgets_the_example_chosen_before(
    example_field: DpsExampleField, monkeypatch: pytest.MonkeyPatch
) -> None:
    event: Any = SimpleNamespace(control=SimpleNamespace(value="0"))
    monkeypatch.setattr(DpsExampleField, "page", MagicMock())
    example_field.cst_examples = [CstSourceSuttaExample("DN1", "a", "new sentence")]
    example_field.update_example_index(event)

    example_field.choose_example()
    dialog = example_field.choose_example_dialog
    dialog.open = True
    example_field.click_choose_example_ok(event)

    assert dialog.open


ClassField = tuple[DpsExampleField, dict[str, ft.TextField]]


@pytest.fixture
def class_field(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ClassField:
    """The class example of a word, with all its fields filled."""
    form = {
        "dps_class_source": ft.TextField(value="AN4.114"),
        "dps_class_sutta": ft.TextField(value="nāgasuttaṃ"),
        "dps_class_example": ft.TextField(value="rañño <b>nāgo</b>"),
        "dps_class_example_translation": ft.TextField(value="a king's elephant"),
        "dps_class_extra": ft.TextField(value="extra"),
        "dps_class_anki": ft.TextField(value="18"),
    }
    toolkit: Any = MagicMock()
    dps_fields: Any = SimpleNamespace(fields=form)
    stash = DpsExampleStashManager(stash_path=tmp_path / "stash.json")
    field = DpsExampleField(
        MagicMock(), "dps_class_example", dps_fields, toolkit, stash_manager=stash
    )
    monkeypatch.setattr(DpsExampleField, "page", MagicMock())
    return field, form


def _load(field: DpsExampleField, button: str, stashed: dict[str, str]) -> None:
    event: Any = None
    if button == "Reload":
        field._stash.stash_shared_example(stashed)
        field._click_reload_example(event)
    else:
        field._stash.last_example = stashed
        field._click_last_example(event)


@pytest.mark.parametrize("button", ["Reload", "Last"])
def test_another_sentence_takes_no_old_translation(
    class_field: ClassField, button: str
) -> None:
    field, form = class_field

    _load(field, button, {"source": "DHP314", "example": "akataṃ dukkaṭaṃ seyyo"})

    assert {name: control.value for name, control in form.items()} == {
        "dps_class_source": "DHP314",
        "dps_class_sutta": "",
        "dps_class_example": "akataṃ dukkaṭaṃ seyyo",
        "dps_class_example_translation": "",
        "dps_class_extra": "",
        "dps_class_anki": "",
    }


def test_a_stash_with_an_empty_example_takes_no_old_translation(
    class_field: ClassField,
) -> None:
    """Pass2Add can stash a source without an example."""
    field, form = class_field

    _load(field, "Reload", {"source": "DHP314", "example": ""})

    assert form["dps_class_source"].value == "DHP314"
    assert form["dps_class_example"].value == ""
    assert form["dps_class_example_translation"].value == ""
    assert form["dps_class_anki"].value == ""


@pytest.mark.parametrize("button", ["Reload", "Last"])
def test_the_same_sentence_keeps_its_translation(
    class_field: ClassField, button: str
) -> None:
    field, form = class_field

    _load(field, button, {"source": "AN4.114", "example": "rañño <b>nāgo</b>"})

    assert form["dps_class_example_translation"].value == "a king's elephant"
    assert form["dps_class_extra"].value == "extra"
    assert form["dps_class_anki"].value == "18"


def test_an_empty_example_keeps_a_translation_typed_first(
    class_field: ClassField,
) -> None:
    field, form = class_field
    form["dps_class_example"].value = ""

    _load(field, "Reload", {"source": "DHP314", "example": "akataṃ dukkaṭaṃ seyyo"})

    assert form["dps_class_example"].value == "akataṃ dukkaṭaṃ seyyo"
    assert form["dps_class_example_translation"].value == "a king's elephant"
