"""Compare the CSVs of anki_csv.py with the Anki deck definitions, word by word and field by field, on the real database."""

import csv
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, joinedload

from db.models import SBS, DpdHeadword
from scripts.export import anki_csv, sbs_anki_deck_config
from scripts.export.sbs_anki_deck_config import DECKS, DeckSpec
from scripts.export.sbs_anki_updater import deck_selector
from tools.paths import ProjectPaths

DB_PATH = ProjectPaths().dpd_db_path
SCHEMA_PATH = (
    Path(sbs_anki_deck_config.__file__).resolve().parent
    / "sbs_anki_schema_snapshot.json"
)
DB_DECKS = [deck for deck in DECKS if deck.source == "db"]

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(not DB_PATH.exists(), reason="needs dpd.db"),
]

Rows = dict[str, dict[str, str]]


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
def csv_rows(
    headwords: list[DpdHeadword], tmp_path_factory: pytest.TempPathFactory
) -> dict[str, Rows]:
    """{deck name: {word id: {field: value}}} as written by anki_csv.py."""
    csv_dir = tmp_path_factory.mktemp("anki_csvs")
    dpspth = SimpleNamespace(
        anki_csvs_dir=csv_dir, sbs_anki_style_dir=csv_dir / "missing"
    )
    class_numbers = sorted({i.sbs.class_anki for i in headwords if i.sbs.class_anki})
    anki_csv.dhp(dpspth, headwords)
    anki_csv.sbs_per(dpspth, headwords)
    anki_csv.parittas(dpspth, headwords)
    anki_csv.dps(dpspth, headwords)
    anki_csv.classes(dpspth, headwords, class_numbers)
    anki_csv.suttas(dpspth, headwords)
    anki_csv.root_phonetic_class(dpspth, headwords, class_numbers)
    anki_csv.vibhanga(dpspth, headwords)

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    rows: dict[str, Rows] = {}
    for deck in DB_DECKS:
        fields = [f for f in schema[deck.deck_name]["fields"] if f != "marks"]
        with open(csv_dir / deck.csv_path_attr, encoding="utf-8", newline="") as f:
            file_rows = list(csv.reader(f, delimiter="\t"))
        # only the deck with tags has them as a last column, for `marks`
        if deck.updates_tags:
            file_rows = [row[:-1] for row in file_rows]
        rows[deck.deck_name] = {
            row[0]: dict(zip(fields, row, strict=True)) for row in file_rows
        }
    return rows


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
    csv_rows: dict[str, Rows],
    deck_words: dict[str, dict[str, DpdHeadword]],
) -> None:
    in_csv = set(csv_rows[deck.deck_name])
    in_deck = set(deck_words[deck.deck_name])
    missing, extra = in_deck - in_csv, in_csv - in_deck
    assert in_deck
    assert not missing and not extra, (
        f"{len(missing)} words missing in the CSV, {len(extra)} too many"
    )


@pytest.mark.parametrize("deck", DB_DECKS, ids=lambda d: d.slug)
def test_csv_and_deck_have_the_same_fields(
    deck: DeckSpec,
    csv_rows: dict[str, Rows],
    deck_words: dict[str, dict[str, DpdHeadword]],
) -> None:
    words = deck_words[deck.deck_name]
    differences: dict[str, int] = {}
    for word_id, row in csv_rows[deck.deck_name].items():
        if word_id not in words:
            continue
        for field, csv_value in row.items():
            value = deck.field_map[field](words[word_id])
            if csv_value != (value or ""):
                differences[field] = differences.get(field, 0) + 1
    assert not differences
