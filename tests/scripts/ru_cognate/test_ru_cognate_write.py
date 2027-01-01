"""Tests for writing the approved ru_cognate word list to the Russian table."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from db.models import Base, DpdHeadword, Russian
from scripts.ru_cognate import ru_cognate_write as wr

WORDS = ["1\tdvāra 1\tдверь", "2\tdvāra 2\tдверь", "3\tti 1\tтри", "4\tnew\tновый"]


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        # id, lemma_1, ru_cognate (None = no russian row)
        data: list[tuple[int, str, str | None]] = [
            (1, "dvāra 1", ""),
            (2, "dvāra 2", "врата"),
            (3, "ti 1", ""),
            (4, "new", None),
            (5, "dvārika", ""),
        ]
        for hw_id, lemma, cognate in data:
            s.add(DpdHeadword(id=hw_id, lemma_1=lemma, root_key="√dvar"))
            if cognate is not None:
                s.add(Russian(id=hw_id, ru_meaning=f"m{hw_id}", ru_cognate=cognate))
        s.commit()
        yield s
    engine.dispose()


def cognates(session: Session) -> dict[int, str]:
    session.expire_all()
    return {r.id: r.ru_cognate for r in session.query(Russian) if r.ru_cognate}


def save(tmp_path: Path, lines: list[str]) -> tuple[Path, Path]:
    words = tmp_path / "words.tsv"
    words.write_text(
        "\n".join(["id\tlemma_1\tru_cognate", *lines]) + "\n", encoding="utf-8"
    )
    return words, tmp_path / "undo.tsv"


def test_dry_run_writes_nothing(session: Session, tmp_path: Path) -> None:
    words, undo = save(tmp_path, WORDS)
    assert wr.run(session, words, undo, apply=False) == 0
    assert cognates(session) == {2: "врата"}
    assert not undo.exists()


def test_plan_sorts_words_into_groups(session: Session, tmp_path: Path) -> None:
    words, _ = save(tmp_path, WORDS)
    plan = wr.make_plan(session, wr.read_words(words))
    assert plan.changes == [(1, "дверь"), (3, "три")]
    assert plan.already_set == [2]
    assert plan.differs == [2]
    assert plan.no_russian_row == [4]


def test_apply_fills_listed_words_only(session: Session, tmp_path: Path) -> None:
    words, undo = save(tmp_path, WORDS)
    assert wr.run(session, words, undo, apply=True) == 0
    # word 5 has the same root but is not listed
    assert cognates(session) == {1: "дверь", 2: "врата", 3: "три"}
    assert session.get_one(Russian, 1).ru_meaning == "m1"
    assert session.get(Russian, 4) is None
    assert undo.read_text(encoding="utf-8") == "id\told\tnew\n1\t\tдверь\n3\t\tтри\n"


def test_equal_database_value_is_not_reported_as_different(
    session: Session, tmp_path: Path
) -> None:
    words, _ = save(tmp_path, ["2\tdvāra 2\tврата"])
    plan = wr.make_plan(session, wr.read_words(words))
    assert (plan.already_set, plan.differs) == ([2], [])


def test_second_apply_writes_nothing(session: Session, tmp_path: Path) -> None:
    words, undo = save(tmp_path, WORDS)
    wr.run(session, words, undo, apply=True)
    undo_before = undo.read_bytes()
    assert wr.run(session, words, undo, apply=True) == 0
    assert undo.read_bytes() == undo_before


@pytest.mark.parametrize(
    "bad",
    [
        "5\tdvārika\tdver",
        "5\tdvārika\t",
        "5\tother\tдверь",
        "99\tx\tдверь",
        WORDS[0],
        "01\tdvāra 1\tдверь",
    ],
    ids=["latin", "empty", "wrong-lemma", "no-headword", "listed-twice", "padded-id"],
)
def test_invalid_word_aborts_before_any_write(
    session: Session, tmp_path: Path, bad: str
) -> None:
    words, undo = save(tmp_path, [*WORDS, bad])
    assert wr.run(session, words, undo, apply=True) == 1
    assert cognates(session) == {2: "врата"}
    assert not undo.exists()


def test_failed_undo_file_rolls_back(session: Session, tmp_path: Path) -> None:
    words, _ = save(tmp_path, WORDS)
    with pytest.raises(OSError):
        wr.run(session, words, tmp_path, apply=True)
    assert cognates(session) == {2: "врата"}
