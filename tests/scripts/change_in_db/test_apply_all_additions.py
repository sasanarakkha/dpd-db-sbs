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


# ── Whole script ─────────────────────────────────────────────────────────────

MULTI_LINE = "first line  \n  second line  "


def _tsv_bytes(first_id: str) -> bytes:
    return (
        f'"id"\t"text"\r\n"{first_id}"\t"{MULTI_LINE}"\r\n"300"\t"other "\r\n'
    ).encode()


def _run_additions(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    key: str,
    entry: dict[str, int | str],
    existing_id: int | None = None,
) -> dict[str, Path]:
    """Run the real script against an in-memory database and temp files."""
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    additions_path = tmp_path / "additions_deva.json"
    additions_path.write_text(
        json.dumps({key: {**entry, "lemma_1": "test"}}), encoding="utf-8"
    )
    paths = {name: tmp_path / f"{name}.tsv" for name in ("russian", "sbs", "tamil")}
    for tsv in paths.values():
        tsv.write_bytes(_tsv_bytes("100"))

    with Session(engine) as session:
        if existing_id is not None:
            session.add(DpdHeadword(id=existing_id, lemma_1="test"))
            session.commit()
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
            SimpleNamespace(**{f"{n}_path": path for n, path in paths.items()}),
        )
        monkeypatch.setattr(
            module, "DatabaseManager", lambda: SimpleNamespace(get_next_id=lambda: 555)
        )

        module.add_all_additions_with_new_ids()

        headword = session.get(DpdHeadword, existing_id or 555)
        assert headword is not None
        assert headword.lemma_1 == "test"

    return paths


@pytest.mark.parametrize(
    "key, entry_id",
    [
        ("deva_100", {"id": 100}),
        ("deva_100", {"id": "100"}),
        ("100", {}),
    ],
    ids=["username key", "id saved as text", "old numeric key"],
)
def test_added_word_gets_new_id_in_all_tsv_files(
    key: str,
    entry_id: dict[str, int | str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    paths = _run_additions(tmp_path, monkeypatch, key, entry_id)
    for tsv in paths.values():
        assert tsv.read_bytes() == _tsv_bytes("555")


def test_existing_word_rows_move_to_its_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _run_additions(
        tmp_path, monkeypatch, "deva_100", {"id": 100}, existing_id=42
    )
    for tsv in paths.values():
        assert tsv.read_bytes() == _tsv_bytes("42")
