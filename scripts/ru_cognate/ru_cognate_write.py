"""Write the approved word list to russian.ru_cognate in dpd.db (dry-run by default)."""

import argparse
import csv
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy.orm import Session

from db.db_helpers import get_db_session
from db.models import DpdHeadword, Russian
from db_tests.single.sbs_test_allowable_characters import AllowableCharacters
from tools.paths import ProjectPaths
from tools.printer import printer as pr

DATA_DIR = Path(__file__).resolve().parents[2] / "shared_data" / "ru_cognate"
WORDS_PATH = DATA_DIR / "words.tsv"
UNDO_PATH = DATA_DIR / "undo.tsv"
COLUMNS = ["id", "lemma_1", "ru_cognate"]
UNDO_HEADER = "id\told\tnew\n"
VALUE_RE = re.compile(r"[а-яё]+(?:, [а-яё]+)*")

Row = dict[str, str]


@dataclass
class WritePlan:
    """What a run would do, worked out before anything is written."""

    changes: list[tuple[int, str]] = field(default_factory=list)
    already_set: list[int] = field(default_factory=list)
    differs: list[int] = field(default_factory=list)
    no_russian_row: list[int] = field(default_factory=list)
    invalid: list[str] = field(default_factory=list)


def read_words(path: Path) -> list[Row]:
    """Read the word list; raise ValueError if the header is not COLUMNS."""
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"{path}: unexpected columns {reader.fieldnames}")
        return [dict(r) for r in reader]


def make_plan(session: Session, rows: list[Row]) -> WritePlan:
    """Check each listed word against the database and sort it into a group."""
    plan = WritePlan()
    allowed = set(AllowableCharacters.ru_meaning_allowed)
    seen: set[int] = set()
    for row in rows:
        label = f"{row['id']} {row['lemma_1']}"
        value = row["ru_cognate"]
        if not VALUE_RE.fullmatch(value) or set(value) - allowed:
            plan.invalid.append(f"{label}: value '{value}'")
            continue
        word_id = int(row["id"])
        if word_id in seen:
            plan.invalid.append(f"{label}: listed twice")
            continue
        seen.add(word_id)
        headword = session.get(DpdHeadword, word_id)
        if headword is None or headword.lemma_1 != row["lemma_1"]:
            found = headword.lemma_1 if headword else "no headword"
            plan.invalid.append(f"{label}: database has '{found}'")
            continue
        russian = session.get(Russian, headword.id)
        if russian is None:
            plan.no_russian_row.append(headword.id)
        elif russian.ru_cognate:
            plan.already_set.append(headword.id)
            if russian.ru_cognate != value:
                plan.differs.append(headword.id)
        else:
            plan.changes.append((headword.id, value))
    return plan


def apply_plan(session: Session, plan: WritePlan, undo_path: Path) -> None:
    """Write the changes in one transaction, with the undo lines saved before the commit."""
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


def run(session: Session, words_path: Path, undo_path: Path, apply: bool) -> int:
    """Plan, report and, with apply, write. Return the exit code."""
    pr.green_tmr("checking the word list")
    rows = read_words(words_path)
    plan = make_plan(session, rows)
    if plan.invalid:
        pr.no(f"{len(plan.invalid)} invalid")
        for problem in plan.invalid:
            pr.amber(problem)
        return 1
    pr.yes(len(rows))

    pr.green(f"{'writing' if apply else 'would write'}: {len(plan.changes)}")
    pr.green(f"already set: {len(plan.already_set)}")
    if plan.differs:
        ids = ", ".join(map(str, plan.differs))
        pr.amber(f"database value differs from the list, not written, ids: {ids}")
    pr.green(f"no russian row: {len(plan.no_russian_row)}")
    if plan.no_russian_row:
        pr.amber(f"no russian row, ids: {', '.join(map(str, plan.no_russian_row))}")
    if not apply:
        pr.green("dry-run, nothing written; use --apply to write")
        return 0

    pr.green_tmr("writing to the database")
    apply_plan(session, plan, undo_path)
    pr.yes(len(plan.changes))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run against dpd.db and the tracked word list."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write to dpd.db")
    args = parser.parse_args(argv)
    pr.tic()
    pr.yellow_title("writing ru_cognate to the Russian table")
    session = get_db_session(ProjectPaths().dpd_db_path)
    try:
        code = run(session, WORDS_PATH, UNDO_PATH, args.apply)
    finally:
        session.close()
    pr.toc()
    return code


if __name__ == "__main__":
    sys.exit(main())
