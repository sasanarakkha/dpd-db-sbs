"""Write the approved ru_cognate ledger values to russian.ru_cognate in dpd.db (dry-run by default)."""

import argparse
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy.orm import Session

from db.db_helpers import get_db_session
from db.models import DpdHeadword, Russian
from db_tests.single.sbs_test_allowable_characters import AllowableCharacters
from scripts.ru_cognate.ru_cognate_ledger import (
    LEDGER_PATH,
    Row,
    final_words,
    read_ledger,
    write_ledger,
)
from tools.paths import ProjectPaths
from tools.printer import printer as pr

UNDO_PATH = LEDGER_PATH.with_name("undo.tsv")
UNDO_HEADER = "id\told\tnew\n"
WORD_RE = re.compile(r"[а-яё]+(?:-[а-яё]+)*")


@dataclass
class WritePlan:
    """What a run would do, worked out before anything is written."""

    changes: list[tuple[int, str]] = field(default_factory=list)
    already_set: list[int] = field(default_factory=list)
    no_russian_row: list[int] = field(default_factory=list)
    invalid: list[str] = field(default_factory=list)
    units: list[Row] = field(default_factory=list)


def find_invalid(rows: list[Row]) -> list[str]:
    """Return one message per row whose ru_final or decision cannot be trusted."""
    allowed = set(AllowableCharacters.ru_meaning_allowed)
    problems: list[str] = []
    for row in rows:
        key = f"{row['unit_type']} {row['unit_key']}"
        words = final_words(row)
        if any(not WORD_RE.fullmatch(w) or set(w) - allowed for w in words):
            problems.append(f"{key}: ru_final '{row['ru_final']}'")
        reviewed = row["status"] in ("verified", "disputed", "written")
        if (words or reviewed) and row["decision"] not in ("y", "n"):
            problems.append(f"{key}: decision '{row['decision']}'")
    return problems


def make_plan(session: Session, rows: list[Row]) -> WritePlan:
    """Match approved units to headwords; return only the problems if any row is invalid."""
    plan = WritePlan(invalid=find_invalid(rows))
    if plan.invalid:
        return plan

    values: dict[tuple[str, str], str] = {}
    for row in rows:
        words = final_words(row)
        if words and row["decision"] == "y":
            values[(row["unit_type"], row["unit_key"])] = ", ".join(words)
            plan.units.append(row)

    existing: dict[int, str] = {
        r.id: r.ru_cognate or "" for r in session.query(Russian.id, Russian.ru_cognate)
    }
    query = session.query(
        DpdHeadword.id, DpdHeadword.root_key, DpdHeadword.family_word
    ).order_by(DpdHeadword.id)
    for hw in query:
        unit = ("root", hw.root_key) if hw.root_key else ("family", hw.family_word)
        value = values.get(unit)
        if value is None:
            continue
        if hw.id not in existing:
            plan.no_russian_row.append(hw.id)
        elif existing[hw.id]:
            plan.already_set.append(hw.id)
        else:
            plan.changes.append((hw.id, value))
    return plan


def apply_plan(session: Session, plan: WritePlan, undo_path: Path) -> None:
    """Write the changes in one transaction, with the undo lines saved before the commit."""
    for unit in plan.units:
        unit["status"] = "written"
    if not plan.changes:
        return
    try:
        for hw_id, value in plan.changes:
            session.query(Russian).filter(Russian.id == hw_id).update(
                {Russian.ru_cognate: value}, synchronize_session=False
            )
        is_new = not undo_path.exists()
        with undo_path.open("a", encoding="utf-8", newline="") as f:
            if is_new:
                f.write(UNDO_HEADER)
            f.writelines(f"{hw_id}\t\t{value}\n" for hw_id, value in plan.changes)
        session.commit()
    except Exception:
        session.rollback()
        raise


def run(session: Session, ledger_path: Path, undo_path: Path, apply: bool) -> int:
    """Plan, report and, with apply, write. Return the exit code."""
    pr.green_tmr("matching approved units to headwords")
    rows = read_ledger(ledger_path)
    plan = make_plan(session, rows)
    if plan.invalid:
        pr.no(f"{len(plan.invalid)} invalid")
        for problem in plan.invalid:
            pr.amber(problem)
        return 1
    pr.yes(len(plan.units))

    pr.green(f"{'writing' if apply else 'would write'}: {len(plan.changes)}")
    pr.green(f"already set: {len(plan.already_set)}")
    pr.green(f"no russian row: {len(plan.no_russian_row)}")
    pr.green("invalid: 0")
    if plan.no_russian_row:
        pr.amber(f"no russian row, ids: {', '.join(map(str, plan.no_russian_row))}")
    if not apply:
        pr.green("dry-run, nothing written; use --apply to write")
        return 0

    pr.green_tmr("writing to the database")
    apply_plan(session, plan, undo_path)
    write_ledger(ledger_path, rows)
    pr.yes(len(plan.changes))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run against dpd.db and the tracked ledger."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write to dpd.db")
    args = parser.parse_args(argv)
    pr.tic()
    pr.yellow_title("writing ru_cognate to the Russian table")
    session = get_db_session(ProjectPaths().dpd_db_path)
    try:
        code = run(session, LEDGER_PATH, UNDO_PATH, args.apply)
    finally:
        session.close()
    pr.toc()
    return code


if __name__ == "__main__":
    sys.exit(main())
