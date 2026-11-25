"""Tests for shifting SBS example set 2 into empty set 1 in sbs_example_shift.py."""

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from db.models import SBS, Base
from scripts.change_in_db.sbs_example_shift import SBS_SET_FIELDS, shift_sbs_examples


def _set(n: int, tag: str) -> dict[str, str]:
    return {f"sbs_{f}_{n}": f"{tag}_{f}" for f in SBS_SET_FIELDS}


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine)()
    yield db
    db.close()


def test_set_2_moves_into_empty_set_1(session: Session) -> None:
    session.add(SBS(id=1, **_set(2, "b")))
    session.commit()

    assert shift_sbs_examples(session) == [1]

    row = session.get(SBS, 1)
    assert row is not None
    for f in SBS_SET_FIELDS:
        assert getattr(row, f"sbs_{f}_1") == f"b_{f}"
        assert getattr(row, f"sbs_{f}_2") == ""


def test_both_sets_filled_untouched(session: Session) -> None:
    session.add(SBS(id=2, **_set(1, "a"), **_set(2, "b")))
    session.commit()

    assert shift_sbs_examples(session) == []

    row = session.get(SBS, 2)
    assert row is not None
    assert row.sbs_example_1 == "a_example"
    assert row.sbs_example_2 == "b_example"


def test_only_set_1_untouched(session: Session) -> None:
    session.add(SBS(id=3, **_set(1, "a")))
    session.commit()

    assert shift_sbs_examples(session) == []

    row = session.get(SBS, 3)
    assert row is not None
    assert row.sbs_example_1 == "a_example"
    assert not row.sbs_example_2
