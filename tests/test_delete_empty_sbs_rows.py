"""The clean-up script deletes only SBS rows without any content."""

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import scripts.change_in_db.delete_empty_sbs_rows as script
from db.models import SBS, Base


@pytest.fixture
def session(monkeypatch: pytest.MonkeyPatch) -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        rows = [SBS(id=i) for i in range(1, 7)]
        rows[1].sbs_index = None  # type: ignore[assignment]
        rows[2].extra_example = "evaṃ me sutaṃ"
        rows[3].class_anki = 5
        rows[4].sbs_index = 12  # type: ignore[assignment]
        rows[5].sbs_notes = "note"
        session.add_all(rows)
        session.commit()
        monkeypatch.setattr(script, "get_db_session", lambda _: session)
        yield session
    engine.dispose()


def _ids(session: Session) -> list[int]:
    return [row.id for row in session.query(SBS).order_by(SBS.id)]


def test_only_empty_rows_are_deleted(session: Session) -> None:
    script.main(dry_run=False)

    assert _ids(session) == [3, 4, 5, 6]


def test_a_dry_run_deletes_nothing(session: Session) -> None:
    script.main(dry_run=True)

    assert _ids(session) == [1, 2, 3, 4, 5, 6]
