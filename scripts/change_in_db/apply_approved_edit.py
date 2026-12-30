#!/usr/bin/env python3

"""Test one approved edit of a headword, Russian or SBS row, write it, and add test exceptions."""

import argparse
import csv
import json
import re
import subprocess
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, NamedTuple, cast

from rich.markup import escape
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from db.db_helpers import get_db_session
from db.models import SBS, DpdHeadword, Russian
from db_tests.db_tests_manager import DbTestManager, InternalTestRow
from db_tests.db_tests_manager import TestFailure as HeadwordTestFailure
from gui2.corrections_manager import CorrectionsManager
from gui2.dps_field_mapping import dps_field_mapping
from gui2.dps_fields import DpsFields
from gui2.dps_test_manager import DpsTestManager
from gui2.dps_test_manager import TestFailure as DpsTestFailure
from gui2.paths import Gui2Paths
from tools.configger import config_read
from tools.paths import ProjectPaths
from tools.paths_dps import DPSPaths
from tools.printer import printer as pr

ROOT = Path(__file__).resolve().parents[2]

MODELS: dict[str, type[DpdHeadword] | type[Russian] | type[SBS]] = {
    "headword": DpdHeadword,
    "russian": Russian,
    "sbs": SBS,
}

# The headword columns that the gui2 form does not hold: derived data and dates.
# An entry of the corrections file must not have them.
NOT_IN_FORM: set[str] = {
    "variant",
    "created_at",
    "updated_at",
    "inflections",
    "inflections_api_ca_eva_iti",
    "inflections_sinhala",
    "inflections_devanagari",
    "inflections_thai",
    "inflections_html",
    "freq_data",
    "freq_html",
    "ebt_count",
}

EXCEPTION_COLUMNS: list[str] = ["test_name", "id", "date", "reason"]

Row = dict[str, Any]


class EditError(Exception):
    """The edit cannot go on. The message says why."""


class Failure(NamedTuple):
    """One failed test; the row number tells tests of the same name apart."""

    test_row: int
    test_name: str
    column: str


@dataclass(frozen=True)
class EditPaths:
    """Every file the script reads or writes."""

    dpd_db: Path
    corrections: Path
    additions: Path
    gui2_exceptions: Path | None
    exceptions: Path
    backups: Path
    headword_tests: Path
    dps_tests: Path


@dataclass(frozen=True)
class Edit:
    """An approved edit: for each column the old and the new value."""

    id: int
    table: str
    comment: str
    changes: dict[str, tuple[Any, Any]]


@dataclass(frozen=True)
class CheckResult:
    """What `check` found out about an edit."""

    lemma: str
    row_exists: bool
    waiting: Row | None
    waiting_not_in_db: list[str]
    new_failures: list[Failure]
    old_failures: list[Failure]


def default_paths() -> EditPaths:
    """The real files, with the corrections file of the gui2 user."""
    gui2_paths = Gui2Paths.for_user(config_read("gui2", "username") or "1", ROOT)
    return EditPaths(
        dpd_db=ProjectPaths().dpd_db_path,
        corrections=gui2_paths.corrections_path,
        additions=gui2_paths.additions_path,
        gui2_exceptions=gui2_paths.db_test_exceptions_path,
        exceptions=ROOT / "kamma/edits/test_exceptions.tsv",
        backups=ROOT / "kamma/edits/backups",
        headword_tests=ProjectPaths().internal_tests_path,
        dps_tests=DPSPaths().internal_tests_path,
    )


# --- reading the edit ---


def load_edit(path: Path) -> Edit:
    """Read the JSON file of an edit and refuse what must not be edited."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        edit = Edit(
            id=data["id"],
            table=data["table"],
            comment=data.get("comment", ""),
            changes={
                column: (values["old"], values["new"])
                for column, values in data["changes"].items()
            },
        )
    except OSError as e:
        raise EditError(f"cannot read the edit file: {e}") from e
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise EditError(f"{path.name} is not a valid edit: {e!r}") from e

    if type(edit.id) is not int:
        raise EditError(f"the id must be a whole number, not {edit.id!r}")
    if not isinstance(edit.table, str) or edit.table not in MODELS:
        raise EditError(f"unknown table '{edit.table}', use: {', '.join(MODELS)}")
    if not edit.changes:
        raise EditError("the edit has no changes")

    columns = MODELS[edit.table].__table__.columns
    for column, (old, new) in edit.changes.items():
        if column not in columns:
            raise EditError(f"column '{column}' does not exist in '{edit.table}'")
        if column == "id" or (edit.table == "headword" and column in NOT_IN_FORM):
            raise EditError(f"column '{column}' must not be edited")
        if type(new) is not columns[column].type.python_type:
            raise EditError(f"the new value of '{column}' has the wrong type")
        if old == new:
            raise EditError(f"old and new value of '{column}' are the same")
        # gui2 removes these spaces when it saves, and nobody sees them in the proposal.
        if isinstance(new, str) and (new != new.strip() or "  " in new):
            raise EditError(f"the new value of '{column}' has stray spaces")
    return edit


def row_values(row: DpdHeadword | Russian | SBS | None) -> Row:
    """All columns of a row; empty for a missing row."""
    if row is None:
        return {}
    return {column: getattr(row, column) for column in row.__table__.columns.keys()}


def load_waiting_entry(path: Path, id_no: int) -> Row | None:
    """The entry of a gui2 corrections or additions file for this word. Unlike the
    managers of gui2 it never moves a damaged file aside, because `check` must not write."""
    if not path.exists():
        return None
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))
        return next(
            (e for e in entries.values() if str(e.get("id")) == str(id_no)), None
        )
    except (OSError, ValueError, AttributeError) as e:
        raise EditError(f"cannot read {path.name}: {e!r}") from e


# --- tests ---


def load_exceptions(path: Path) -> set[tuple[str, str]]:
    """The owner's exceptions as (test name, id or 'all')."""
    if not path.exists():
        return set()
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file, delimiter="\t")
        if reader.fieldnames != EXCEPTION_COLUMNS:
            raise EditError(f"{path.name} has wrong columns: {reader.fieldnames}")
        exceptions = {(row["test_name"], row["id"]) for row in reader}
    for test_name, id_no in exceptions:
        if not test_name or not (id_no == "all" or (id_no or "").isdigit()):
            raise EditError(f"{path.name} has a wrong line: '{test_name}', '{id_no}'")
    return exceptions


def headword_test_manager(paths: EditPaths) -> DbTestManager:
    """The manager behind the Pass1 and Pass2 tabs of gui2."""
    manager = DbTestManager(paths.gui2_exceptions)
    manager.tests_path = paths.headword_tests
    manager.internal_tests_list = manager.load_tests()
    if not manager.internal_tests_list:
        raise EditError(f"{paths.headword_tests.name} has no tests")
    return manager


def dps_test_manager(paths: EditPaths) -> DpsTestManager:
    """The manager behind the DPS tab of gui2."""
    manager = DpsTestManager(None)
    manager.tests_path = paths.dps_tests
    manager.load_tests()
    if manager.load_error:
        raise EditError(manager.load_error)
    return manager


def load_test_list(paths: EditPaths, table: str) -> list[InternalTestRow]:
    """The tests that belong to a table."""
    try:
        if table == "headword":
            return headword_test_manager(paths).internal_tests_list
        return dps_test_manager(paths).current_tests
    except (OSError, ValueError, TypeError, csv.Error) as e:
        raise EditError(f"cannot read the tests: {e!r}") from e


def dps_values(
    headword: DpdHeadword, russian: Russian | None, sbs: SBS | None
) -> dict[str, str]:
    """The values the DPS tab would show, made by the code of the tab itself."""
    values = dict.fromkeys(dps_field_mapping, "")

    def set_value(field_name: str, value: object) -> None:
        values[field_name] = str(value)

    tab = SimpleNamespace(
        fields={name: name for name in dps_field_mapping},
        _set_field_value=set_value,
        view=SimpleNamespace(page=SimpleNamespace(update=lambda: None)),
    )
    DpsFields.populate_dps_tab(cast(Any, tab), headword, russian, sbs)
    return values


def run_tests(
    paths: EditPaths, table: str, id_no: int, subject: DpdHeadword | dict[str, str]
) -> list[Failure]:
    """The failed tests without the owner's exceptions. Raises if they cannot run."""
    exceptions = load_exceptions(paths.exceptions)
    try:
        if isinstance(subject, DpdHeadword):
            _, found = headword_test_manager(paths).run_all_tests_on_headword(subject)
        else:
            _, found = dps_test_manager(paths).run_all_tests_on_values(subject)
    except (OSError, ValueError, TypeError, csv.Error, re.error) as e:
        raise EditError(f"the tests for '{table}' cannot run: {e!r}") from e

    failures: list[Failure] = []
    for item in found:
        if not isinstance(item, HeadwordTestFailure | DpsTestFailure):
            raise EditError(
                f"the test file for '{table}' is damaged: line {item.test_row}, "
                f"{item.test_name}, {item.invalid_field_name} '{item.invalid_value}'"
            )
        if {(item.test_name, "all"), (item.test_name, str(id_no))} & exceptions:
            continue
        failures.append(Failure(item.test_row, item.test_name, item.error_column))
    return failures


# --- check ---


def check_edit(session: Session, edit: Edit, paths: EditPaths) -> CheckResult:
    """Compare the old values with the database and run the tests on the present and
    on the new values. Writes nothing."""
    headword = session.get(DpdHeadword, edit.id)
    if headword is None:
        raise EditError(f"no headword with id {edit.id}")
    model = MODELS[edit.table]
    row = headword if edit.table == "headword" else session.get(model, edit.id)
    present = row_values(row)

    for column, (old, _new) in edit.changes.items():
        if row is None and old not in ("", None):
            raise EditError(f"there is no '{edit.table}' row, but '{column}' is given")
        if row is not None and present[column] != old:
            raise EditError(
                f"'{column}' has another value in the database: '{present[column]}'"
            )

    waiting = None
    waiting_not_in_db: list[str] = []
    new_values = {column: new for column, (_old, new) in edit.changes.items()}

    if edit.table == "headword":
        if load_waiting_entry(paths.additions, edit.id) is not None:
            raise EditError(
                f"the headword is new and still waits in {paths.additions.name}, "
                "where the main project does not know it yet: edit it in gui2"
            )
        waiting = load_waiting_entry(paths.corrections, edit.id)
        waiting_values = entry_columns(waiting)
        waiting_not_in_db = [
            column
            for column, value in waiting_values.items()
            if (value or "") != (present[column] or "")
        ]
        for column in edit.changes:
            if column in waiting_not_in_db:
                raise EditError(
                    f"a correction with another '{column}' already waits: "
                    f"'{waiting_values[column]}'"
                )
        present |= waiting_values
        before: DpdHeadword | dict[str, str] = DpdHeadword(**present)
        after: DpdHeadword | dict[str, str] = DpdHeadword(**(present | new_values))
    else:
        russian = session.get(Russian, edit.id)
        sbs = session.get(SBS, edit.id)
        before = dps_values(headword, russian, sbs)
        # A row that was never saved has no defaults, so fill the missing one here.
        if edit.table == "russian":
            russian = Russian(**({"id": edit.id} | present | new_values))
        else:
            sbs = SBS(**({"id": edit.id} | present | new_values))
        after = dps_values(headword, russian, sbs)

    failures_before = run_tests(paths, edit.table, edit.id, before)
    failures_after = run_tests(paths, edit.table, edit.id, after)
    return CheckResult(
        lemma=headword.lemma_1,
        row_exists=row is not None,
        waiting=waiting,
        waiting_not_in_db=waiting_not_in_db,
        new_failures=[f for f in failures_after if f not in failures_before],
        old_failures=[f for f in failures_after if f in failures_before],
    )


def entry_columns(entry: Row | None) -> Row:
    """The headword columns of a corrections entry, without its id."""
    columns = DpdHeadword.__table__.columns
    return {k: v for k, v in (entry or {}).items() if k in columns and k != "id"}


def print_check(edit: Edit, result: CheckResult) -> None:
    """Show the differences and the tests."""
    pr.green_title(escape(f"{result.lemma} ({edit.id}), {edit.table}"))
    for column, (old, new) in edit.changes.items():
        pr.cyan(column)
        pr.white(escape(f"  old: {old}"))
        pr.white(escape(f"  new: {new}"))
    if not result.row_exists:
        pr.amber(f"no '{edit.table}' row yet, it will be created")
    if result.waiting is not None:
        changed = ", ".join(result.waiting.get("_changed", []))
        pr.amber(f"a correction already waits for this word: {changed}")
    if result.waiting_not_in_db:
        pr.amber(f"  not in dpd.db yet: {', '.join(result.waiting_not_in_db)}")

    for failure in result.new_failures:
        pr.red(escape(f"NEW failure: {failure.test_name} [{failure.column}]"))
    for failure in result.old_failures:
        pr.amber(escape(f"old failure: {failure.test_name} [{failure.column}]"))
    if not result.new_failures and not result.old_failures:
        pr.green("no test fails")


# --- write ---


def gui2_is_running() -> bool:
    """True if a gui2 window or server runs. It rewrites the corrections file at each
    save from what it read at its start, so a change made meanwhile would be lost."""
    found = subprocess.run(
        ["pgrep", "-f", "gui2/main.py"], capture_output=True, check=False
    )
    if found.returncode > 1:
        raise EditError("cannot find out whether gui2 runs")
    return found.returncode == 0


def save_backup(paths: EditPaths, edit: Edit, row: Row, waiting: Row | None) -> Path:
    """Save the full row as it is now, and the waiting correction."""
    paths.backups.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S_%f")
    path = paths.backups / f"{stamp}_{edit.table}_{edit.id}.json"
    backup = {
        "table": edit.table,
        "id": edit.id,
        "row": row or None,
        "corrections_entry": waiting,
    }
    path.write_text(
        json.dumps(backup, ensure_ascii=False, indent=4, default=str), encoding="utf-8"
    )
    return path


def save_correction(
    paths: EditPaths, edit: Edit, row: Row, waiting: Row | None
) -> None:
    """Put the word into the corrections file, in the form gui2 writes."""
    manager = CorrectionsManager(
        cast(
            Any,
            SimpleNamespace(paths=SimpleNamespace(corrections_path=paths.corrections)),
        )
    )
    values = {k: v for k, v in row.items() if k not in NOT_IN_FORM}
    values |= entry_columns(waiting)
    values |= {column: new for column, (_old, new) in edit.changes.items()}

    changed = list((waiting or {}).get("_changed", []))
    changed += [column for column in edit.changes if column not in changed]
    comments = [str((waiting or {}).get("comment") or ""), edit.comment]
    comment = "; ".join(dict.fromkeys(c for c in comments if c))
    manager.update_corrections(DpdHeadword(**values), comment, changed)


def write_edit(session: Session, edit: Edit, paths: EditPaths) -> Path:
    """Backup, write and read back. Database and corrections file change together
    or not at all. Returns the backup file."""
    model = MODELS[edit.table]
    row = session.get(model, edit.id)
    before = row_values(row)
    waiting = None
    old_file: bytes | None = None
    if edit.table == "headword":
        waiting = load_waiting_entry(paths.corrections, edit.id)
        if paths.corrections.exists():
            old_file = paths.corrections.read_bytes()
    backup = save_backup(paths, edit, before, waiting)

    new_values = {column: new for column, (_old, new) in edit.changes.items()}
    committed = False
    try:
        if row is None:
            session.add(model(id=edit.id, **new_values))
        else:
            for column, new in new_values.items():
                setattr(row, column, new)
        session.flush()
        if edit.table == "headword":
            save_correction(paths, edit, before, waiting)
        session.commit()
        committed = True
    finally:
        if not committed:
            session.rollback()
            if edit.table == "headword":
                if old_file is None:
                    paths.corrections.unlink(missing_ok=True)
                elif paths.corrections.read_bytes() != old_file:
                    paths.corrections.write_bytes(old_file)

    read_back(session, edit, paths, before, backup)
    return backup


def read_back(
    session: Session, edit: Edit, paths: EditPaths, before: Row, backup: Path
) -> None:
    """Read the row in a new session: only the approved columns may have changed."""
    with Session(session.get_bind()) as fresh:
        after = row_values(fresh.get(MODELS[edit.table], edit.id))
    expected = {column: new for column, (_old, new) in edit.changes.items()}
    wrong = [c for c, new in expected.items() if after.get(c) != new]
    # `updated_at` is set by the database model itself at each change.
    wrong += [
        c
        for c, old in before.items()
        if c not in expected and c != "updated_at" and after.get(c) != old
    ]
    if edit.table == "headword":
        entry = load_waiting_entry(paths.corrections, edit.id) or {}
        wrong += [
            f"{c} (corrections file)"
            for c, new in expected.items()
            if entry.get(c) != new
        ]
    if wrong:
        raise EditError(f"wrong after the write: {', '.join(wrong)}. Backup: {backup}")


# --- exceptions ---


def add_exception(
    paths: EditPaths, table: str, test_name: str, id_no: str, reason: str
) -> Path:
    """Add an exception for one word or for all. Returns the file it went into."""
    if id_no != "all" and not id_no.isdigit():
        raise EditError(f"'{id_no}' is neither an id nor 'all'")
    if not reason.strip():
        raise EditError("an exception needs a reason")

    # Some test names end in a space, which nobody sees or types.
    names = [
        test.test_name
        for test in load_test_list(paths, table)
        if test.test_name.strip() == test_name.strip()
    ]
    if not names:
        raise EditError(f"no test '{test_name}' for '{table}'")

    if table != "headword" and id_no != "all":
        manager = dps_test_manager(paths)
        if not manager.add_exception(names[0], int(id_no)):
            raise EditError(f"the exception was not saved in {paths.dps_tests.name}")
        return paths.dps_tests

    if (names[0], id_no) not in load_exceptions(paths.exceptions):
        is_new = not paths.exceptions.exists()
        paths.exceptions.parent.mkdir(parents=True, exist_ok=True)
        line_is_open = not is_new and not paths.exceptions.read_bytes().endswith(b"\n")
        with open(paths.exceptions, "a", newline="", encoding="utf-8") as file:
            if line_is_open:
                file.write("\n")
            writer = csv.writer(file, delimiter="\t", lineterminator="\n")
            if is_new:
                writer.writerow(EXCEPTION_COLUMNS)
            writer.writerow([names[0], id_no, date.today().isoformat(), reason.strip()])
    return paths.exceptions


# --- command line ---


def run_check_or_write(args: argparse.Namespace, paths: EditPaths) -> None:
    """The commands `check` and `write`."""
    edit = load_edit(args.file)
    if args.command == "write":
        if edit.table == "sbs":
            raise EditError("SBS rows are written by kamma/edits/scripts/sbs_sync.py")
        if edit.table == "headword" and paths.corrections.name == "corrections.json":
            raise EditError("config.ini names no contributor in [gui2] username")

    with get_db_session(paths.dpd_db) as session:
        result = check_edit(session, edit, paths)
        print_check(edit, result)
        if result.new_failures:
            raise EditError(
                "a new failure blocks the edit: correct the text, add an exception, "
                "or drop the edit"
            )
        if args.command == "check":
            return
        if gui2_is_running():
            raise EditError("gui2 is running, close it first")
        if not args.apply:
            pr.amber("dry run, nothing was written (use --apply)")
            return
        backup = write_edit(session, edit, paths)
    pr.green(escape(f"written and read back, backup: {backup}"))


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check", help="show the differences and the tests")
    check.add_argument("file", type=Path, help="JSON file of the edit")

    write = commands.add_parser("write", help="check, then write (headword, russian)")
    write.add_argument("file", type=Path, help="JSON file of the edit")
    write.add_argument("--apply", action="store_true", help="really write")

    add = commands.add_parser("except", help="add an exception to a test")
    add.add_argument("table", choices=list(MODELS))
    add.add_argument("test_name")
    add.add_argument("id", help="headword id, or 'all'")
    add.add_argument("--reason", required=True)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None, paths: EditPaths | None = None) -> int:
    args = parse_args(argv)
    paths = paths or default_paths()
    try:
        if args.command == "except":
            file = add_exception(
                paths, args.table, args.test_name, args.id, args.reason
            )
            pr.green(escape(f"exception for '{args.test_name}' ({args.id}): {file}"))
        else:
            run_check_or_write(args, paths)
    except (EditError, OSError, SQLAlchemyError) as e:
        pr.red(escape(f"STOPPED: {e}"))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
