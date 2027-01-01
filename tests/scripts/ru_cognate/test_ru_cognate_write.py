"""Tests for writing approved ru_cognate ledger values to the Russian table."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from db.models import Base, DpdHeadword, Russian
from scripts.ru_cognate import ru_cognate_ledger as led
from scripts.ru_cognate import ru_cognate_write as wr


def unit(
    unit_type: str, key: str, final: str, decision: str = "y", status: str = "verified"
) -> led.Row:
    row = dict.fromkeys(led.COLUMNS, "")
    return row | {
        "unit_type": unit_type,
        "unit_key": key,
        "ru_final": final,
        "decision": decision,
        "status": status,
    }


ROWS = [
    unit("root", "√dvar", "дверь"),
    unit("root", "√gas", "жрать", decision="n"),
    unit("family", "ti", "три"),
    unit("family", "eka", "non", status="disputed"),
]


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        # id, root_key, family_word, ru_cognate (None = no russian row)
        data: list[tuple[int, str, str, str | None]] = [
            (1, "√dvar", "", ""),
            (2, "√dvar", "", "врата"),
            (3, "√dvar", "", None),
            (4, "√gas", "", ""),
            (5, "", "ti", ""),
            (6, "√tar", "ti", ""),
            (7, "", "eka", ""),
            (8, "", "", ""),
        ]
        for hw_id, root, family, cognate in data:
            s.add(
                DpdHeadword(
                    id=hw_id, lemma_1=f"w {hw_id}", root_key=root, family_word=family
                )
            )
            if cognate is not None:
                s.add(Russian(id=hw_id, ru_meaning=f"m{hw_id}", ru_cognate=cognate))
        s.commit()
        yield s
    engine.dispose()


def cognates(session: Session) -> dict[int, str]:
    session.expire_all()
    return {r.id: r.ru_cognate for r in session.query(Russian) if r.ru_cognate}


def save(tmp_path: Path, rows: list[led.Row]) -> tuple[Path, Path]:
    ledger = tmp_path / "ledger.tsv"
    led.write_ledger(ledger, rows)
    return ledger, tmp_path / "undo.tsv"


def test_dry_run_writes_nothing(session: Session, tmp_path: Path) -> None:
    ledger, undo = save(tmp_path, ROWS)
    before = ledger.read_bytes()
    assert wr.run(session, ledger, undo, apply=False) == 0
    assert cognates(session) == {2: "врата"}
    assert ledger.read_bytes() == before
    assert not undo.exists()


def test_plan_sorts_headwords_into_groups(session: Session) -> None:
    plan = wr.make_plan(session, ROWS)
    assert plan.changes == [(1, "дверь"), (5, "три")]
    assert plan.already_set == [2]
    assert plan.no_russian_row == [3]


def test_apply_writes_approved_units_only(session: Session, tmp_path: Path) -> None:
    ledger, undo = save(tmp_path, ROWS)
    assert wr.run(session, ledger, undo, apply=True) == 0
    assert cognates(session) == {1: "дверь", 2: "врата", 5: "три"}
    assert session.get_one(Russian, 1).ru_meaning == "m1"
    assert session.get(Russian, 3) is None
    assert undo.read_text(encoding="utf-8") == "id\told\tnew\n1\t\tдверь\n5\t\tтри\n"
    statuses = [r["status"] for r in led.read_ledger(ledger)]
    assert statuses == ["written", "verified", "written", "disputed"]


def test_second_apply_writes_nothing(session: Session, tmp_path: Path) -> None:
    ledger, undo = save(tmp_path, ROWS)
    wr.run(session, ledger, undo, apply=True)
    undo_before = undo.read_bytes()
    assert wr.make_plan(session, led.read_ledger(ledger)).changes == []
    assert wr.run(session, ledger, undo, apply=True) == 0
    assert undo.read_bytes() == undo_before


def test_written_unit_fills_a_new_headword(session: Session, tmp_path: Path) -> None:
    ledger, undo = save(tmp_path, ROWS)
    wr.run(session, ledger, undo, apply=True)
    session.add(DpdHeadword(id=9, lemma_1="w 9", root_key="", family_word="ti"))
    session.add(Russian(id=9))
    session.commit()
    plan = wr.make_plan(session, led.read_ledger(ledger))
    assert plan.changes == [(9, "три")]


@pytest.mark.parametrize(
    "bad",
    [
        unit("family", "x", "tri"),
        unit("family", "x", "три четыре"),
        unit("family", "x", "три", decision=""),
    ],
    ids=["latin", "missing-comma", "undecided"],
)
def test_invalid_row_aborts_before_any_write(
    session: Session, tmp_path: Path, bad: led.Row
) -> None:
    ledger, undo = save(tmp_path, [*ROWS, bad])
    assert wr.run(session, ledger, undo, apply=True) == 1
    assert cognates(session) == {2: "врата"}
    assert not undo.exists()


def test_failed_undo_file_rolls_back(session: Session, tmp_path: Path) -> None:
    ledger, _ = save(tmp_path, ROWS)
    with pytest.raises(OSError):
        wr.run(session, ledger, tmp_path, apply=True)
    assert cognates(session) == {2: "врата"}
    assert led.read_ledger(ledger)[0]["status"] == "verified"
