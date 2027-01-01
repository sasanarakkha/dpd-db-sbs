"""Compare the words of the CSVs of anki_csv.py with those of the Anki decks, on the real database."""

import csv
from types import SimpleNamespace
from typing import cast

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, joinedload

from db.models import SBS, DpdHeadword
from scripts.export import anki_csv
from scripts.export.sbs_anki_deck_config import DECKS, DeckSpec, deck_selector
from tools.paths import ProjectPaths
from tools.paths_dps import DPSPaths

DB_PATH = ProjectPaths().dpd_db_path
DB_DECKS = [deck for deck in DECKS if deck.source == "db"]

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(not DB_PATH.exists(), reason="needs dpd.db"),
]


@pytest.fixture(scope="module")
def headwords() -> list[DpdHeadword]:
    """All headwords with SBS data, from a read-only connection."""
    engine = create_engine(f"sqlite:///file:{DB_PATH}?mode=ro&uri=true")
    with Session(engine) as session:
        return (
            session.query(DpdHeadword)
            .join(SBS, SBS.id == DpdHeadword.id)
            .options(
                joinedload(DpdHeadword.sbs),
                joinedload(DpdHeadword.ru),
                joinedload(DpdHeadword.rt),
            )
            .all()
        )


@pytest.fixture(scope="module")
def csv_words(
    headwords: list[DpdHeadword], tmp_path_factory: pytest.TempPathFactory
) -> dict[str, set[str]]:
    """{deck name: word ids} as written by anki_csv.py."""
    csv_dir = tmp_path_factory.mktemp("anki_csvs")
    dpspth = SimpleNamespace(
        anki_csvs_dir=csv_dir, sbs_anki_style_dir=csv_dir / "missing"
    )
    class_numbers = sorted({i.sbs.class_anki for i in headwords if i.sbs.class_anki})
    anki_csv.deck_csvs(cast(DPSPaths, dpspth), headwords, class_numbers)

    words: dict[str, set[str]] = {}
    for deck in DB_DECKS:
        with open(csv_dir / deck.csv_path_attr, encoding="utf-8", newline="") as f:
            words[deck.deck_name] = {row[0] for row in csv.reader(f, delimiter="\t")}
    return words


@pytest.fixture(scope="module")
def deck_words(headwords: list[DpdHeadword]) -> dict[str, dict[str, DpdHeadword]]:
    """{deck name: {word id: headword}} as chosen by deck_selector."""
    words: dict[str, dict[str, DpdHeadword]] = {d.deck_name: {} for d in DB_DECKS}
    for i in headwords:
        for target in deck_selector(i):
            words[target.split("::")[0]][str(i.id)] = i
    return words


@pytest.mark.parametrize("deck", DB_DECKS, ids=lambda d: d.slug)
def test_csv_and_deck_have_the_same_words(
    deck: DeckSpec,
    csv_words: dict[str, set[str]],
    deck_words: dict[str, dict[str, DpdHeadword]],
) -> None:
    in_csv = csv_words[deck.deck_name]
    in_deck = set(deck_words[deck.deck_name])
    missing, extra = in_deck - in_csv, in_csv - in_deck
    assert in_deck
    assert not missing and not extra, (
        f"{len(missing)} words missing in the CSV, {len(extra)} too many"
    )
