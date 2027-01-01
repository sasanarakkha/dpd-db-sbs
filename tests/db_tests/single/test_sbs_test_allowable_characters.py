"""Tests for the character lists of db_tests/single/sbs_test_allowable_characters.py."""

import re

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from db.models import SBS, Base, DpdRoot, Russian
from db_tests.single import sbs_test_allowable_characters as script

LISTS = script.AllowableCharacters


def left_over(column: str, text: str) -> str:
    """What remains of a text when the allowed characters of its column are taken out."""
    allowed = dict(LISTS.sbs_data + LISTS.ru_data + LISTS.roots_ru_data)[column]
    return re.sub(script.join_allowed(allowed), "", text)


@pytest.mark.parametrize(
    ("data_name", "model"),
    [("sbs_data", SBS), ("ru_data", Russian), ("roots_ru_data", DpdRoot)],
)
def test_every_column_exists(data_name: str, model: type) -> None:
    columns = [column for column, _ in getattr(LISTS, data_name)]
    assert columns
    assert [c for c in columns if c not in model.__table__.columns] == []


@pytest.mark.parametrize(
    ("column", "text", "expected"),
    [
        ("class_example", "eso me <b>attā</b>", ""),
        ("class_example", "pariyāyena; chattiṃsa", ";"),
        ("ru_cognate", "дверь", ""),
        ("ru_cognate", "door", "door"),
        ("class_source", "MN48 (simpl)", ""),
        ("class_source", "MN48 (modif)", ""),
        ("class_source", "MN48 (simple)", "()"),
        ("ru_notes", "[пер. ИИ] слово", ""),
        ("ru_notes", "[слово]", "[]"),
        ("ru_meaning", "сутта (SN56.11)", ""),
        ("ru_meaning", "сутта (SN 56.11)", "SN"),
        ("ru_meaning", "birth", "birth"),
        ("ru_meaning", "т\u0323", ""),
        ("discourses_sutta", "sahetu-aniccasutta", ""),
        ("class_extra", "extra", ""),
        ("class_extra", "tax", "tax"),
    ],
)
def test_left_over(column: str, text: str, expected: str) -> None:
    assert left_over(column, text) == expected


def test_find_wrong_characters_names_the_rows() -> None:
    rows = [(1, "a;"), (2, "b"), (3, ";;")]
    assert script.find_wrong_characters(rows, ["a", "b"]) == {";": [1, 3]}


def run_main(
    records: list[SBS | Russian | DpdRoot],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> str:
    """Run main() on a small database in memory and return its output on one line."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all(records)
        session.commit()
        monkeypatch.setattr(script, "get_db_session", lambda _path: session)
        script.main()
    return " ".join(capsys.readouterr().out.split())


def test_main_names_the_row_of_each_table(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = DpdRoot(root="√test", root_ru_meaning="идтиQ")
    records = [
        SBS(id=35618, sbs_meaning="goжes"),
        Russian(id=78541, ru_meaning="дверьZ"),
        root,
    ]
    output = run_main(records, monkeypatch, capsys)
    assert "rows: 1 (35618)" in output
    assert "rows: 1 (78541)" in output
    assert "rows: 1 (√test)" in output
    assert re.search(r"class_anki ok\b", output)


def test_main_names_a_hundred_rows(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    records = [SBS(id=number, sbs_meaning="ж") for number in range(1, 102)]
    output = run_main(list(records), monkeypatch, capsys)
    first_hundred = ", ".join(str(number) for number in range(1, 101))
    assert f"rows: 101 ({first_hundred}, ...)" in output
