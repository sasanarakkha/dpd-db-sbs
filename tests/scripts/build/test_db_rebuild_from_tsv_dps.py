"""Tests for the TSV checks and the unmatched-row question of the DPS rebuild."""

import builtins
import csv
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from db.models import SBS, Base, DpdHeadword, DpdRoot, Russian, Tamil
from scripts.build import db_rebuild_from_tsv_dps as mod

TABLES = {"russian": Russian, "sbs": SBS, "tamil": Tamil}


def write_rows(path: Path, rows: list[list[str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        csv.writer(f, delimiter="\t", quoting=csv.QUOTE_ALL).writerows(rows)


def read_ids(path: Path) -> list[str]:
    with path.open(newline="", encoding="utf-8") as f:
        return [row[0] for row in csv.reader(f, delimiter="\t")]


@pytest.fixture
def paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """Good TSV files, one row each with a known id."""
    found = SimpleNamespace()
    for name, model in TABLES.items():
        columns = [c.name for c in model.__mapper__.columns]
        path = tmp_path / f"{name}.tsv"
        write_rows(path, [columns, ["1"] + [""] * (len(columns) - 1)])
        setattr(found, f"{name}_path", path)
    found.ru_root_path = tmp_path / "ru_roots.tsv"
    write_rows(
        found.ru_root_path,
        [["root", "root_ru_meaning", "sanskrit_root_ru_meaning"], ["√kar", "a", "b"]],
    )
    monkeypatch.setattr(mod, "DPSPaths", lambda: found)
    return found


def check_only() -> int:
    try:
        mod.main(["--check-only"])
    except SystemExit as error:
        return int(error.code or 0)
    return 0


def forbid_database(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(_path: Path) -> None:
        raise AssertionError("the database was opened")

    monkeypatch.setattr(mod, "get_db_session", fail)


def test_check_only_accepts_good_files(
    paths: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    forbid_database(monkeypatch)
    assert check_only() == 0


@pytest.mark.parametrize("damage", ["missing", "duplicate", "column", "empty"])
@pytest.mark.parametrize(
    "name", ["russian_path", "sbs_path", "tamil_path", "ru_root_path"]
)
def test_check_only_rejects_a_damaged_file(
    paths: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    damage: str,
) -> None:
    forbid_database(monkeypatch)
    path: Path = getattr(paths, name)
    if damage == "missing":
        path.unlink()
    elif damage == "empty":
        path.write_bytes(b"")
    else:
        with path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f, delimiter="\t"))
        if damage == "duplicate":
            rows.append(rows[1])
        else:
            rows[0][-1] = "renamed"
        write_rows(path, rows)

    assert check_only() == 1


@pytest.fixture
def rebuild(paths: SimpleNamespace, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """Add an unmatched row to all three tables and use an in-memory database."""
    for name in TABLES:
        path: Path = getattr(paths, f"{name}_path")
        with path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f, delimiter="\t"))
        write_rows(path, rows + [["99"] + [""] * (len(rows[0]) - 1)])

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(DpdHeadword(id=1, lemma_1="a"))
        session.add(DpdRoot(root="√kar"))
        session.commit()
    monkeypatch.setattr(mod, "get_db_session", lambda _path: Session(engine))
    monkeypatch.delenv("CI", raising=False)
    paths.engine = engine
    return paths


def table_files(paths: SimpleNamespace) -> list[Path]:
    return [getattr(paths, f"{name}_path") for name in TABLES]


def test_no_stops_and_changes_no_file(
    rebuild: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    questions: list[str] = []
    monkeypatch.setattr(builtins, "input", lambda q: questions.append(q) or "n")
    before = [path.read_bytes() for path in table_files(rebuild)]

    with pytest.raises(SystemExit) as error:
        mod.main([])

    assert error.value.code == 1
    assert len(questions) == 1
    assert [path.read_bytes() for path in table_files(rebuild)] == before


@pytest.mark.parametrize("ci", [False, True])
def test_unmatched_rows_are_removed(
    rebuild: SimpleNamespace, monkeypatch: pytest.MonkeyPatch, ci: bool
) -> None:
    questions: list[str] = []
    monkeypatch.setattr(builtins, "input", lambda q: questions.append(q) or "y")
    if ci:
        monkeypatch.setenv("CI", "true")

    mod.main([])

    assert len(questions) == (0 if ci else 1)
    for path in table_files(rebuild):
        assert read_ids(path) == ["id", "1"]
    with Session(rebuild.engine) as session:
        for model in TABLES.values():
            assert session.query(model).count() == 1
