"""Approved edits: checked against the tests, written with a backup, undone when a
write fails. Everything runs on a temporary database and temporary files."""

import csv
import importlib
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

import flet as ft
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import db.db_helpers
import scripts.change_in_db.apply_approved_edit as script
from db.models import SBS, Base, DpdHeadword, DpdRoot, Russian
from gui2.dps_field_mapping import dps_field_mapping
from gui2.dps_fields import DpsFields

COLUMNS = [
    "test_name",
    *[
        f"search_{part}_{i}"
        for i in range(1, 7)
        for part in ("column", "sign", "string")
    ],
    "error_column",
    "exceptions",
    "iterations",
    "display_1",
    "display_2",
    "display_3",
]

WAITING_ENTRY = {"id": 8, "notes": "other word", "comment": "", "_changed": ["notes"]}


def write_tests(path: Path, tests: list[tuple[str, str, str, str]]) -> None:
    """A test file; each test is (name, column, sign, string) and fails on a match."""
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file, COLUMNS, delimiter="\t", restval="", quoting=csv.QUOTE_ALL
        )
        writer.writeheader()
        for name, column, sign, string in tests:
            writer.writerow(
                {
                    "test_name": name,
                    "search_column_1": column,
                    "search_sign_1": sign,
                    "search_string_1": string,
                    "error_column": column,
                    "exceptions": "[]",
                    "iterations": "10",
                }
            )


@pytest.fixture
def paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> script.EditPaths:
    made = script.EditPaths(
        dpd_db=tmp_path / "test.db",
        corrections=tmp_path / "corrections_deva.json",
        additions=tmp_path / "additions_deva.json",
        gui2_exceptions=tmp_path / "db_test_exceptions_deva.tsv",
        exceptions=tmp_path / "edits" / "test_exceptions.tsv",
        backups=tmp_path / "edits" / "backups",
        headword_tests=tmp_path / "headword_tests.tsv",
        dps_tests=tmp_path / "dps_tests.tsv",
    )
    write_tests(
        made.headword_tests,
        [
            ("no bad meaning", "meaning_1", "contains", "bad"),
            ("lit is missing", "meaning_lit", "is empty", ""),
        ],
    )
    write_tests(
        made.dps_tests,
        [
            ("no bad russian", "dps_ru_meaning", "contains", "плохо"),
            ("twice", "dps_ru_notes", "contains", "one"),
            ("twice", "dps_ru_notes", "contains", "two"),
        ],
    )
    made.corrections.write_text(
        json.dumps({"deva_8": WAITING_ENTRY}, ensure_ascii=False, indent=4),
        encoding="utf-8",
    )

    engine = create_engine(f"sqlite:///{made.dpd_db}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(DpdRoot(root="√test 1", root_meaning="test", root_group=1))
        session.add(
            DpdHeadword(
                id=7,
                lemma_1="test 1",
                pos="pr",
                grammar="pr",
                verb="caus",
                trans="trans",
                plus_case="+acc",
                neg="neg",
                meaning_1="old",
                root_key="√test 1",
                synonym="syn",
                construction="a + b",
                inflections="a,b",
            )
        )
        session.add(DpdHeadword(id=8, lemma_1="test 2", meaning_1="x"))
        session.add(Russian(id=7, ru_meaning="старое", ru_notes="n"))
        session.add(SBS(id=7, sbs_notes="s", dhp_example="e", sbs_class=3))
        session.commit()
    engine.dispose()

    monkeypatch.setattr(script, "gui2_is_running", lambda: False)
    return made


def run(
    paths: script.EditPaths,
    command: str,
    table: str,
    changes: dict[str, tuple[Any, Any]],
    *options: str,
    id_no: int = 7,
    comment: str = "",
) -> int:
    file = paths.dpd_db.with_name("edit.json")
    edit = {
        "id": id_no,
        "table": table,
        "comment": comment,
        "changes": {c: {"old": old, "new": new} for c, (old, new) in changes.items()},
    }
    file.write_text(json.dumps(edit), encoding="utf-8")
    return script.main([command, str(file), *options], paths)


def read_row(paths: script.EditPaths, model: Any, id_no: int = 7) -> dict[str, Any]:
    with Session(create_engine(f"sqlite:///{paths.dpd_db}")) as session:
        return script.row_values(session.get(model, id_no))


def read_entries(paths: script.EditPaths) -> dict[str, Any]:
    return json.loads(paths.corrections.read_text(encoding="utf-8"))


# --- check ---


def test_wrong_old_value_stops(
    paths: script.EditPaths, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(paths, "check", "headword", {"meaning_1": ("other", "new")}) == 1
    assert "another value in the database: 'old'" in capsys.readouterr().out


@pytest.mark.parametrize(
    "table, column",
    [
        ("headword", "id"),
        ("headword", "updated_at"),
        ("headword", "inflections"),
        ("headword", "freq_data"),
        ("headword", "ebt_count"),
        ("headword", "no_such_column"),
        ("russian", "id"),
        ("russian", "meaning_1"),
    ],
)
def test_refused_column(paths: script.EditPaths, table: str, column: str) -> None:
    before = read_row(paths, DpdHeadword)
    assert run(paths, "write", table, {column: ("a,b", "x")}, "--apply") == 1
    assert read_row(paths, DpdHeadword) == before


@pytest.mark.parametrize(
    "new, message",
    [
        ("old", "are the same"),
        (5, "wrong type"),
        ("new ", "stray spaces"),
        ("a  b", "stray spaces"),
    ],
)
def test_refused_value(
    paths: script.EditPaths,
    capsys: pytest.CaptureFixture[str],
    new: object,
    message: str,
) -> None:
    assert run(paths, "check", "headword", {"meaning_1": ("old", new)}) == 1
    assert message in capsys.readouterr().out


@pytest.mark.parametrize("id_no", [99, 7.9, True, "7"])
def test_refused_id(paths: script.EditPaths, id_no: Any) -> None:
    changes = {"meaning_1": ("old", "new")}
    assert run(paths, "check", "headword", changes, id_no=id_no) == 1


def test_old_value_for_a_missing_row_stops(paths: script.EditPaths) -> None:
    assert run(paths, "check", "russian", {"ru_meaning": ("x", "y")}, id_no=8) == 1


def test_new_failure_blocks(
    paths: script.EditPaths, capsys: pytest.CaptureFixture[str]
) -> None:
    changes = {"meaning_1": ("old", "bad")}
    assert run(paths, "write", "headword", changes, "--apply") == 1
    out = capsys.readouterr().out
    assert "NEW failure: no bad meaning" in out
    assert "old failure: lit is missing" in out
    assert read_row(paths, DpdHeadword)["meaning_1"] == "old"
    assert list(read_entries(paths)) == ["deva_8"]


def test_old_failure_only_warns(
    paths: script.EditPaths, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(paths, "check", "headword", {"meaning_1": ("old", "new")}) == 0
    out = capsys.readouterr().out
    assert "old failure: lit is missing [meaning_lit]" in out
    assert "NEW" not in out


@pytest.mark.parametrize("damage", ["missing", "empty", "wrong sign", "bad regex"])
@pytest.mark.parametrize("table", ["headword", "russian"])
def test_tests_that_cannot_run_block(
    paths: script.EditPaths, table: str, damage: str
) -> None:
    file = paths.headword_tests if table == "headword" else paths.dps_tests
    column = "meaning_1" if table == "headword" else "dps_ru_meaning"
    if damage == "missing":
        file.unlink()
    elif damage == "empty":
        write_tests(file, [])
    elif damage == "wrong sign":
        write_tests(file, [("t", column, "is like", "x")])
    else:
        write_tests(file, [("t", column, "contains", "(")])
    changes = (
        {"meaning_1": ("old", "new")}
        if table == "headword"
        else {"ru_meaning": ("старое", "новое")}
    )
    assert run(paths, "write", table, changes, "--apply") == 1
    assert read_row(paths, DpdHeadword)["meaning_1"] == "old"
    assert read_row(paths, Russian)["ru_meaning"] == "старое"


def test_russian_is_tested_with_the_dps_tests(
    paths: script.EditPaths, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(paths, "check", "russian", {"ru_meaning": ("старое", "плохо")}) == 1
    assert "NEW failure: no bad russian" in capsys.readouterr().out


def test_sbs_can_be_checked_but_not_written(paths: script.EditPaths) -> None:
    changes = {"dhp_example": ("e", "new")}
    assert run(paths, "check", "sbs", changes) == 0
    assert run(paths, "write", "sbs", changes, "--apply") == 1
    assert read_row(paths, SBS)["dhp_example"] == "e"


def test_dps_values_are_those_of_the_real_tab(paths: script.EditPaths) -> None:
    """The same row in real gui2 fields, set by the real `_set_field_value`."""
    tab: Any = object.__new__(DpsFields)
    tab.fields = {name: ft.TextField(value="") for name in dps_field_mapping}
    tab.view = script.SimpleNamespace(page=script.SimpleNamespace(update=lambda: None))
    with Session(create_engine(f"sqlite:///{paths.dpd_db}")) as session:
        rows = [session.get(model, 7) for model in (DpdHeadword, Russian, SBS)]
        headword, russian, sbs = rows
        assert isinstance(headword, DpdHeadword)
        tab.populate_dps_tab(headword, russian, sbs)
        values = script.dps_values(headword, russian, sbs)  # type: ignore[arg-type]
    assert values == {name: field.value for name, field in tab.fields.items()}
    assert values["dps_grammar"] == "pr, neg, caus, trans, (+acc)"
    assert values["dps_root"].startswith("√test 1")


# --- exceptions ---


@pytest.mark.parametrize(
    "id_no, silent_for", [("all", {7, 8}), ("7", {7})], ids=["all", "one word"]
)
def test_exception_silences_a_headword_test(
    paths: script.EditPaths,
    capsys: pytest.CaptureFixture[str],
    id_no: str,
    silent_for: set[int],
) -> None:
    args = ["except", "headword", "lit is missing", id_no, "--reason", "not used"]
    assert script.main(args, paths) == 0
    assert script.main(args, paths) == 0
    lines = paths.exceptions.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2, "header and one line, also when added twice"

    for word, old in ((7, "old"), (8, "x")):
        capsys.readouterr()
        run(paths, "check", "headword", {"meaning_1": (old, "new")}, id_no=word)
        silent = "lit is missing" not in capsys.readouterr().out
        assert silent == (word in silent_for)


def test_dps_exception_goes_into_the_dps_file(paths: script.EditPaths) -> None:
    changes = {"ru_meaning": ("старое", "плохо")}
    assert run(paths, "check", "russian", changes) == 1
    args = ["except", "russian", "no bad russian", "7", "--reason", "fine here"]
    assert script.main(args, paths) == 0
    assert run(paths, "check", "russian", changes) == 0
    assert not paths.exceptions.exists()
    assert '"[7]"' in paths.dps_tests.read_text(encoding="utf-8")


def test_dps_exception_for_a_shared_name_reaches_both(paths: script.EditPaths) -> None:
    changes = {"ru_notes": ("n", "two")}
    assert run(paths, "check", "russian", changes) == 1
    args = ["except", "russian", "twice", "7", "--reason", "fine here"]
    assert script.main(args, paths) == 0
    assert run(paths, "check", "russian", changes) == 0


def test_gui2_exception_is_respected(paths: script.EditPaths) -> None:
    assert paths.gui2_exceptions is not None
    paths.gui2_exceptions.write_text("no bad meaning\t7\n", encoding="utf-8")
    assert run(paths, "check", "headword", {"meaning_1": ("old", "bad")}) == 0


@pytest.mark.parametrize(
    "name, id_no, reason",
    [("no such test", "7", "r"), ("lit is missing", "x", "r")]
    + [("lit is missing", "7", " ")],
)
def test_wrong_exception_is_refused(
    paths: script.EditPaths, name: str, id_no: str, reason: str
) -> None:
    args = ["except", "headword", name, id_no, "--reason", reason]
    assert script.main(args, paths) == 1
    assert not paths.exceptions.exists()


def test_exception_after_a_line_without_an_end(paths: script.EditPaths) -> None:
    paths.exceptions.parent.mkdir()
    paths.exceptions.write_text(
        "test_name\tid\tdate\treason\nlit is missing\t8\t2026-01-01\tr",
        encoding="utf-8",
    )
    args = ["except", "headword", "no bad meaning", "7", "--reason", "fine here"]
    assert script.main(args, paths) == 0
    assert script.load_exceptions(paths.exceptions) == {
        ("lit is missing", "8"),
        ("no bad meaning", "7"),
    }


def test_exception_finds_a_name_that_ends_in_a_space(paths: script.EditPaths) -> None:
    write_tests(paths.headword_tests, [("irreg form ", "meaning_1", "contains", "b")])
    args = ["except", "headword", "irreg form", "7", "--reason", "fine here"]
    assert script.main(args, paths) == 0
    assert run(paths, "check", "headword", {"meaning_1": ("old", "b")}) == 0


def test_damaged_exceptions_file_blocks(paths: script.EditPaths) -> None:
    paths.exceptions.parent.mkdir()
    paths.exceptions.write_text("no bad meaning\tall\n", encoding="utf-8")
    assert run(paths, "check", "headword", {"meaning_1": ("old", "new")}) == 1


# --- write ---


@pytest.mark.parametrize("running", [False, True], ids=["dry run", "gui2 runs"])
def test_nothing_is_written(
    paths: script.EditPaths,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    running: bool,
) -> None:
    monkeypatch.setattr(script, "gui2_is_running", lambda: running)
    options = ["--apply"] if running else []
    file_before = paths.corrections.read_bytes()
    for table, changes in (
        ("headword", {"meaning_1": ("old", "new")}),
        ("russian", {"ru_meaning": ("старое", "новое")}),
    ):
        assert run(paths, "write", table, changes, *options) == int(running)
        message = "gui2 is running" if running else "dry run"
        assert message in capsys.readouterr().out
    assert read_row(paths, DpdHeadword)["meaning_1"] == "old"
    assert read_row(paths, Russian)["ru_meaning"] == "старое"
    assert paths.corrections.read_bytes() == file_before
    assert not paths.backups.exists()


def test_russian_write_changes_one_column(paths: script.EditPaths) -> None:
    before = read_row(paths, Russian)
    changes = {"ru_meaning": ("старое", "новое")}
    assert run(paths, "write", "russian", changes, "--apply") == 0
    assert read_row(paths, Russian) == before | {"ru_meaning": "новое"}
    (backup,) = paths.backups.iterdir()
    assert json.loads(backup.read_text(encoding="utf-8"))["row"] == before
    assert list(read_entries(paths)) == ["deva_8"]


def test_missing_russian_row_is_created(
    paths: script.EditPaths, capsys: pytest.CaptureFixture[str]
) -> None:
    changes = {"ru_meaning": ("", "новое")}
    assert run(paths, "write", "russian", changes, "--apply", id_no=8) == 0
    assert "it will be created" in capsys.readouterr().out
    assert read_row(paths, Russian, 8)["ru_meaning"] == "новое"


def test_headword_write_adds_an_entry_as_gui2_does(paths: script.EditPaths) -> None:
    before = read_row(paths, DpdHeadword)
    changes = {"meaning_1": ("old", "new"), "notes": ("", "n")}
    assert run(paths, "write", "headword", changes, "--apply", comment="why") == 0

    after = read_row(paths, DpdHeadword)
    assert after.pop("updated_at") is not None
    before.pop("updated_at")
    assert after == before | {"meaning_1": "new", "notes": "n"}

    entries = read_entries(paths)
    assert entries["deva_8"] == WAITING_ENTRY
    entry = entries["deva_7"]
    assert set(entry) == (
        set(DpdHeadword.__table__.columns.keys()) - script.NOT_IN_FORM
    ) | {"comment", "_changed"}
    assert entry["_changed"] == ["meaning_1", "notes"]
    assert entry["comment"] == "why"
    assert entry["id"] == 7
    assert (entry["meaning_1"], entry["pos"]) == ("new", "pr")


def test_waiting_entry_is_extended(paths: script.EditPaths) -> None:
    first = {"meaning_1": ("old", "new")}
    assert run(paths, "write", "headword", first, "--apply", comment="one") == 0
    second = {"notes": ("", "n")}
    assert run(paths, "write", "headword", second, "--apply", comment="two") == 0
    backups = [
        json.loads(p.read_text(encoding="utf-8"))["corrections_entry"]
        for p in sorted(paths.backups.iterdir())
    ]
    assert backups[0] is None
    assert backups[1]["_changed"] == ["meaning_1"]
    entry = read_entries(paths)["deva_7"]
    assert entry["_changed"] == ["meaning_1", "notes"]
    assert (entry["meaning_1"], entry["notes"]) == ("new", "n")
    assert entry["comment"] == "one; two"
    assert len(read_entries(paths)) == 2


def test_waiting_text_that_is_not_in_the_database(paths: script.EditPaths) -> None:
    """Entry 8 waits with a note that dpd.db does not have."""
    note = {"notes": ("", "mine")}
    assert run(paths, "write", "headword", note, "--apply", id_no=8) == 1
    assert read_entries(paths)["deva_8"] == WAITING_ENTRY

    meaning = {"meaning_1": ("x", "y")}
    assert run(paths, "write", "headword", meaning, "--apply", id_no=8) == 0
    entry = read_entries(paths)["deva_8"]
    assert (entry["notes"], entry["meaning_1"]) == ("other word", "y")
    assert entry["_changed"] == ["notes", "meaning_1"]


def test_new_headword_waiting_in_additions_is_refused(
    paths: script.EditPaths, capsys: pytest.CaptureFixture[str]
) -> None:
    paths.additions.write_text(json.dumps({"deva_7": {"id": "7"}}), encoding="utf-8")
    changes = {"meaning_1": ("old", "new")}
    assert run(paths, "write", "headword", changes, "--apply") == 1
    assert "still waits in additions_deva.json" in capsys.readouterr().out
    assert read_row(paths, DpdHeadword)["meaning_1"] == "old"

    russian = {"ru_meaning": ("старое", "новое")}
    assert run(paths, "check", "russian", russian) == 0


def test_failed_file_save_undoes_the_database(
    paths: script.EditPaths,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fail(*_args: object) -> None:
        raise OSError("disk full")

    file_before = paths.corrections.read_bytes()
    monkeypatch.setattr(script.CorrectionsManager, "_save_dict", fail)
    changes = {"meaning_1": ("old", "new")}
    assert run(paths, "write", "headword", changes, "--apply") == 1
    assert "STOPPED: disk full" in capsys.readouterr().out
    assert read_row(paths, DpdHeadword)["meaning_1"] == "old"
    assert paths.corrections.read_bytes() == file_before


@pytest.mark.parametrize("file_exists", [True, False])
def test_failed_commit_undoes_the_file(
    paths: script.EditPaths, monkeypatch: pytest.MonkeyPatch, file_exists: bool
) -> None:
    file_before = paths.corrections.read_bytes()
    if not file_exists:
        paths.corrections.unlink()
    seen: list[bool] = []

    def fail(_session: Session) -> None:
        seen.append("deva_7" in read_entries(paths))
        raise RuntimeError("commit failed")

    monkeypatch.setattr(Session, "commit", fail)
    with pytest.raises(RuntimeError, match="commit failed"):
        run(paths, "write", "headword", {"meaning_1": ("old", "new")}, "--apply")
    assert seen == [True], "the file was saved before the commit"
    assert read_row(paths, DpdHeadword)["meaning_1"] == "old"
    if file_exists:
        assert paths.corrections.read_bytes() == file_before
    else:
        assert not paths.corrections.exists()


def test_wrong_value_after_the_write_is_reported(
    paths: script.EditPaths, capsys: pytest.CaptureFixture[str]
) -> None:
    """A database trigger changes another column behind the script's back."""
    engine = create_engine(f"sqlite:///{paths.dpd_db}")
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "create trigger t after update of ru_meaning on russian "
            "begin update russian set ru_notes = 'lost' where id = new.id; end"
        )
    changes = {"ru_meaning": ("старое", "новое")}
    assert run(paths, "write", "russian", changes, "--apply") == 1
    assert "wrong after the write: ru_notes" in capsys.readouterr().out


def test_real_process_check_finds_gui2(
    monkeypatch: pytest.MonkeyPatch, paths: script.EditPaths
) -> None:
    """The fixture replaces the check, so ask for the real one."""
    monkeypatch.undo()
    process = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)", "gui2/main.py"]
    )
    try:
        assert script.gui2_is_running()
    finally:
        process.kill()
        process.wait()


def test_damaged_corrections_file_stays_in_place(paths: script.EditPaths) -> None:
    paths.corrections.write_text("{", encoding="utf-8")
    changes = {"meaning_1": ("old", "new")}
    assert run(paths, "write", "headword", changes, "--apply") == 1
    assert paths.corrections.read_text(encoding="utf-8") == "{"
    assert read_row(paths, DpdHeadword)["meaning_1"] == "old"


def test_primary_user_has_no_corrections_file(paths: script.EditPaths) -> None:
    primary = replace(
        paths, corrections=paths.corrections.with_name("corrections.json")
    )
    changes = {"meaning_1": ("old", "new")}
    assert run(primary, "write", "headword", changes, "--apply") == 1
    assert read_row(paths, DpdHeadword)["meaning_1"] == "old"


def test_entry_changes_nothing_when_applied_again(
    paths: script.EditPaths, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`apply_all_corrections.py` reads the entry at the next rebuild."""
    changes = {"meaning_1": ("old", "new")}
    assert run(paths, "write", "headword", changes, "--apply") == 0
    entry = read_entries(paths)["deva_7"]

    with Session(create_engine(f"sqlite:///{paths.dpd_db}")) as session:
        # The module opens its session on import, so patch before importing.
        name = "scripts.change_in_db.apply_all_corrections"
        monkeypatch.setattr(db.db_helpers, "get_db_session", lambda _path: session)
        monkeypatch.delitem(sys.modules, name, raising=False)
        module = importlib.import_module(name)
        monkeypatch.delitem(sys.modules, name)
        headword = session.get(DpdHeadword, 7)
        assert module._apply_correction(headword, entry) is False
        entry["meaning_1"] = "newer"
        assert module._apply_correction(headword, entry) is True
