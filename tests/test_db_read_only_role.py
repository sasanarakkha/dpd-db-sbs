"""Verify the contributor-server role makes get_db_session read-only, as sync-pro probes rely on."""

import sqlite3
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from db.db_helpers import get_db_session

# db_helpers caches one engine per path, so each test needs its own file (tmp_path).


@pytest.fixture
def db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A one-row database, with the role from the local config.ini hidden."""
    monkeypatch.delenv("DPD_GUI2_ROLE", raising=False)
    monkeypatch.setattr("tools.server_mode.config_read", lambda *_: None)
    path = tmp_path / "probe.db"
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE word (meaning TEXT)")
    connection.execute("INSERT INTO word VALUES ('old')")
    connection.commit()
    connection.close()
    return path


def _update(db_path: Path) -> None:
    with get_db_session(db_path) as session:
        session.execute(text("UPDATE word SET meaning = 'new'"))
        session.commit()


def _read(db_path: Path) -> str:
    connection = sqlite3.connect(db_path)
    try:
        return connection.execute("SELECT meaning FROM word").fetchone()[0]
    finally:
        connection.close()


def test_write_is_refused_with_the_role(
    db_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DPD_GUI2_ROLE", "contributor-server")

    with pytest.raises(OperationalError, match="readonly"):
        _update(db_path)

    assert _read(db_path) == "old"


def test_same_write_succeeds_without_the_role(db_path: Path) -> None:
    _update(db_path)

    assert _read(db_path) == "new"
