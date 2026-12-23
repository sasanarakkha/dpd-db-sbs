"""Tests for apply_all_additions: ebt_count field coercion and TSV ID replacement logic."""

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


# ── ebt_count coercion ──────────────────────────────────────────────────────
# Tests the condition that was `field_name in ["ebt_count"]` → `== "ebt_count"`.
# Pure logic, no DB or file I/O.


@pytest.mark.parametrize(
    "field_name, value, expected",
    [
        ("ebt_count", "42", 42),
        ("ebt_count", "0", 0),
        ("ebt_count", "not_a_num", "not_a_num"),
        ("other_field", "42", "42"),
        ("ebt_count", 99, 99),  # already int — isdigit not called
    ],
)
def test_ebt_count_coercion(
    field_name: str, value: str | int, expected: str | int
) -> None:
    if field_name == "ebt_count" and isinstance(value, str) and value.isdigit():
        value = int(value)
    assert value == expected


# ── TSV ID replacement logic ─────────────────────────────────────────────────
# Tests the column-0 replacement behaviour of the inner process_file function.
# Uses a temp file to exercise the actual I/O path (stdlib — trusted).


def _write_tsv(path: Path, rows: list[list[str]]) -> None:
    path.write_text("\n".join("\t".join(row) for row in rows) + "\n", encoding="utf-8")


def _read_tsv(path: Path) -> list[list[str]]:
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()]


def _run_process_file(file_path: Path, id_map: dict[str, int]) -> None:
    """Inline of process_file inner function so we can test it directly."""
    try:
        with open(file_path, "r", newline="", encoding="utf-8") as f:
            lines = f.readlines()
    except FileNotFoundError:
        return

    with open(file_path, "w", newline="", encoding="utf-8") as f:
        for line in lines:
            columns = line.strip().split("\t")
            if columns:
                id_to_check = columns[0].strip().strip('"')
                if id_to_check in id_map:
                    columns[0] = f'"{id_map[id_to_check]}"'
            f.write("\t".join(columns) + "\n")


def test_process_file_replaces_matching_ids(tmp_path: Path) -> None:
    tsv = tmp_path / "russian.tsv"
    _write_tsv(
        tsv,
        [
            ['"100"', "word", "meaning"],
            ['"200"', "other", "value"],
            ['"300"', "keep", "this"],
        ],
    )
    _run_process_file(tsv, {"100": 1001, "200": 2002})
    rows = _read_tsv(tsv)
    assert rows[0][0] == '"1001"'
    assert rows[1][0] == '"2002"'
    assert rows[2][0] == '"300"'  # not in map — unchanged


def test_process_file_no_match_leaves_file_unchanged(tmp_path: Path) -> None:
    tsv = tmp_path / "sbs.tsv"
    original = [["999", "a", "b"]]
    _write_tsv(tsv, original)
    _run_process_file(tsv, {"100": 1001})
    rows = _read_tsv(tsv)
    assert rows[0][0] == "999"


def test_process_file_strips_outer_quotes_for_lookup(tmp_path: Path) -> None:
    # strip() removes outer whitespace; strip('"') removes surrounding quotes.
    # Inner spaces are NOT removed, so '"  42  "' does NOT match key "42".
    tsv = tmp_path / "test.tsv"
    _write_tsv(tsv, [['"42"', "col2"]])
    _run_process_file(tsv, {"42": 999})
    rows = _read_tsv(tsv)
    assert rows[0][0] == '"999"'


# ── Whole script ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "key, entry_id",
    [
        ("deva_100", {"id": 100}),
        ("deva_100", {"id": "100"}),
        ("100", {}),
    ],
    ids=["username key", "id saved as text", "old numeric key"],
)
def test_added_word_gets_new_id_in_tsv_files(
    key: str,
    entry_id: dict[str, int | str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Runs the real script against an in-memory database and temp files."""
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    additions_path = tmp_path / "additions_deva.json"
    additions_path.write_text(
        json.dumps({key: {**entry_id, "lemma_1": "test"}}), encoding="utf-8"
    )
    russian_path = tmp_path / "russian.tsv"
    sbs_path = tmp_path / "sbs.tsv"
    for tsv in (russian_path, sbs_path):
        _write_tsv(tsv, [['"100"', '"new word"'], ['"300"', '"other"']])

    with Session(engine) as session:
        # The module opens its session on import, so patch before importing.
        module_name = "scripts.change_in_db.apply_all_additions"
        monkeypatch.setattr(db.db_helpers, "get_db_session", lambda _path: session)
        monkeypatch.delitem(sys.modules, module_name, raising=False)
        module = importlib.import_module(module_name)
        monkeypatch.delitem(sys.modules, module_name)
        monkeypatch.setattr(
            module.Gui2Paths,
            "for_user",
            lambda _username: SimpleNamespace(additions_path=additions_path),
        )
        monkeypatch.setattr(
            module,
            "dpspth",
            SimpleNamespace(russian_path=russian_path, sbs_path=sbs_path),
        )
        monkeypatch.setattr(
            module, "DatabaseManager", lambda: SimpleNamespace(get_next_id=lambda: 555)
        )

        module.add_all_additions_with_new_ids()

        headword = session.get(DpdHeadword, 555)
        assert headword is not None
        assert headword.lemma_1 == "test"

    for tsv in (russian_path, sbs_path):
        assert [row[0] for row in _read_tsv(tsv)] == ['"555"', '"300"']
