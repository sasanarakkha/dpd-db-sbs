"""Which lookup keys the Russian webapp suggests while typing."""

from collections.abc import Generator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from db.models import Base, Lookup
from exporter.webapp.preloads_ru import make_headwords_clean_set_ru


@pytest.fixture
def db_session() -> Generator[Session]:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_only_keys_the_russian_page_can_show_are_suggested(
    db_session: Session,
) -> None:
    db_session.add_all(
        [
            Lookup(lookup_key="english", epd='[["a", "b", "c"]]'),
            Lookup(lookup_key="русский", rpd='[["a", "b", "c"]]'),
            Lookup(lookup_key="both", epd='[["a"]]', rpd='[["a"]]'),
            Lookup(lookup_key="neither"),
        ]
    )
    db_session.commit()

    assert make_headwords_clean_set_ru(db_session) == {"русский", "both"}
