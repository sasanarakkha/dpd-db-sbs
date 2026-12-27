"""Tests that the DPS backup never leaves a TSV file blanked or cut off."""

from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from unittest.mock import MagicMock

import pytest
from sqlalchemy.orm.session import Session

from db.backup_tsv import backup_dps
from tools.paths_dps import DPSPaths

OLD = "old content\n"


def session_with(records: list[object]) -> Session:
    session = MagicMock()
    session.query.return_value.all.return_value = records
    return cast(Session, session)


def root(meaning: str) -> SimpleNamespace:
    return SimpleNamespace(
        root="√kar",
        sanskrit_root="kṛ",
        root_ru_meaning=meaning,
        sanskrit_root_ru_meaning="x",
    )


def backup_roots(path: Path, records: list[object]) -> None:
    backup_dps.backup_roots_ru(
        session_with(records), cast(DPSPaths, SimpleNamespace()), str(path)
    )


def test_blank_russian_root_meanings_are_not_written(tmp_path: Path) -> None:
    path = tmp_path / "ru_roots.tsv"
    path.write_text(OLD, encoding="utf-8")
    backup_roots(path, [root(""), root("")])
    assert path.read_text(encoding="utf-8") == OLD


def test_russian_root_meanings_are_written(tmp_path: Path) -> None:
    path = tmp_path / "ru_roots.tsv"
    path.write_text(OLD, encoding="utf-8")
    backup_roots(path, [root("делать"), root("")])
    assert "делать" in path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "backup", [backup_dps.backup_ru, backup_dps.backup_sbs, backup_dps.backup_ta]
)
def test_backup_that_fails_halfway_keeps_the_old_file(
    tmp_path: Path, backup: Callable[[Session, DPSPaths, str], None]
) -> None:
    path = tmp_path / "table.tsv"
    path.write_text(OLD, encoding="utf-8")

    class Broken:
        def __getattr__(self, name: str) -> str:
            raise RuntimeError(name)

    with pytest.raises(RuntimeError):
        backup(session_with([Broken()]), cast(DPSPaths, SimpleNamespace()), str(path))

    assert path.read_text(encoding="utf-8") == OLD
