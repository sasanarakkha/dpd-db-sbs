"""Tests for the check of bold words in the SBS examples."""

import importlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from db.models import SBS, Base, DpdHeadword

with patch("db.db_helpers.get_db_session") as session_at_import:
    script = importlib.import_module(
        "db_tests.single.sbs_test_bold_example_inflections"
    )

FIELD = "sbs.discourses_example"
EXAMPLE = "evaṃ <b>ddhammo</b> ca <b>saṅgho</b>"


def _g(example: str | None = EXAMPLE, **kwargs: Any) -> Any:
    sbs = None if example is None else SimpleNamespace(discourses_example=example)
    word = SimpleNamespace(
        id=1, lemma_1="dhamma", pos="masc", meaning_combo="", sbs=sbs
    )
    values: dict[str, Any] = {
        "i": word,
        "field": FIELD,
        "bold_words": ["old"],
        "bold_word": "<b>ddhammo</b>",
        "clean_bold_word": "ddhammo",
        "inflections_list": ["dhamma"],
        "counter": 1,
        "counter_total": 1,
        "count_string": "1 / 1",
        "pass_no": "pass2",
        "db_session": MagicMock(),
    }
    values.update(kwargs)
    return SimpleNamespace(**values)


def test_import_does_not_load_the_database() -> None:
    assert session_at_import.call_count == 0


def test_database_is_loaded_at_the_start(monkeypatch: pytest.MonkeyPatch) -> None:
    session = MagicMock()
    query = session.return_value.query.return_value
    query.options.return_value.all.return_value = ["word"]
    monkeypatch.setattr(script, "get_db_session", session)
    monkeypatch.setattr(script.GlobalVars, "load_json", lambda self: {"1": []})
    g = script.GlobalVars()
    assert g.db == ["word"]
    assert g.json == {"1": []}
    assert session.call_count == 1


def test_find_all_bold_words() -> None:
    g = _g()
    script.find_all_bold_words(g)
    assert g.bold_words == ["<b>ddhammo</b>", "<b>saṅgho</b>"]


def test_a_repeated_bold_word_is_found_once() -> None:
    g = _g("<b>ddhammo</b> ca <b>saṅgho</b> ca <b>ddhammo</b>")
    script.find_all_bold_words(g)
    assert g.bold_words == ["<b>ddhammo</b>", "<b>saṅgho</b>"]


@pytest.mark.parametrize("example", [None, ""])
def test_find_no_bold_words(example: str | None) -> None:
    g = _g(example)
    script.find_all_bold_words(g)
    assert g.bold_words == []


def test_find_no_bold_words_in_an_empty_column() -> None:
    g = _g()
    g.i.sbs.discourses_example = None
    script.find_all_bold_words(g)
    assert g.bold_words == []


def test_find_bold_words_in_a_field_of_the_headword() -> None:
    g = _g(field="example_1")
    g.i.example_1 = "a <b>buddho</b>"
    script.find_all_bold_words(g)
    assert g.bold_words == ["<b>buddho</b>"]


def test_answer_y_saves_the_session(monkeypatch: pytest.MonkeyPatch) -> None:
    answers = iter(["y", ""])
    monkeypatch.setattr("builtins.input", lambda: next(answers))
    monkeypatch.setattr(script, "pyperclip", MagicMock())
    g = _g()
    script.test7(g)
    assert g.db_session.commit.call_count == 1
    assert g.i.sbs.discourses_example == EXAMPLE.replace(
        "<b>ddhammo</b>", "d<b>dhammo</b>"
    )


def test_answer_n_keeps_the_example(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("builtins.input", lambda: "n")
    next_test = MagicMock()
    monkeypatch.setattr(script, "test8", next_test)
    g = _g()
    script.test7(g)
    assert g.i.sbs.discourses_example == EXAMPLE
    assert g.db_session.commit.call_count == 0
    next_test.assert_called_once_with(g)


def test_first_pass_does_not_ask(monkeypatch: pytest.MonkeyPatch) -> None:
    next_test = MagicMock()
    monkeypatch.setattr(script, "test8", next_test)
    g = _g(pass_no="pass1")
    script.test7(g)
    assert g.counter_total == 2
    next_test.assert_called_once_with(g)


@pytest.mark.parametrize(
    "inflection, word, shown",
    [
        ("dhamma", "dhammā", False),
        ("muni", "munī", False),
        ("bhikkhu", "bhikkhū", False),
        ("dhammaṃ", "dhammam", False),
        ("dhammaṃ", "dhamman", False),
        ("dhamma", "buddho", True),
        ("dhamma", "dhammasaṅgahā", True),
    ],
)
def test_last_position(
    monkeypatch: pytest.MonkeyPatch, inflection: str, word: str, shown: bool
) -> None:
    printer = MagicMock()
    monkeypatch.setattr(script, "printer", printer)
    script.test8(_g(clean_bold_word=word, inflections_list=[inflection]))
    assert printer.called is shown


def test_json_is_saved_and_loaded(tmp_path: Path) -> None:
    path = tmp_path / "pass.json"
    g: Any = SimpleNamespace(pth=SimpleNamespace(bold_example_path=path), json={})
    assert script.GlobalVars.load_json(g) == {}
    g.save_json = lambda: script.GlobalVars.save_json(g)
    script.GlobalVars.update_json(g, 1, "dhammaṃ")
    script.GlobalVars.update_json(g, 1, "dhammā")
    assert json.loads(path.read_text(encoding="utf-8")) == {"1": ["dhammaṃ", "dhammā"]}
    assert script.GlobalVars.load_json(g) == {"1": ["dhammaṃ", "dhammā"]}


def test_answer_y_is_in_the_database(monkeypatch: pytest.MonkeyPatch) -> None:
    """A real small database: a stand-in would not notice that nothing is saved."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(DpdHeadword(id=1, lemma_1="dhamma", pos="masc"))
        session.add(SBS(id=1, discourses_example=EXAMPLE))
        session.commit()
    monkeypatch.setattr(script, "get_db_session", lambda path: Session(engine))
    monkeypatch.setattr(script, "pyperclip", MagicMock())
    answers = iter(["y", ""])
    monkeypatch.setattr("builtins.input", lambda: next(answers))
    g = script.GlobalVars()
    g.i, g.field, g.pass_no = g.db[0], FIELD, "pass2"
    g.bold_word, g.clean_bold_word = "<b>ddhammo</b>", "ddhammo"
    script.test7(g)
    with Session(engine) as session:
        row = session.get(SBS, 1)
        assert row is not None
        assert row.discourses_example == "evaṃ d<b>dhammo</b> ca <b>saṅgho</b>"


def test_answer_y_keeps_an_edit_made_meanwhile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """gui2 changes the example while the question waits for its answer."""
    engine = create_engine(f"sqlite:///{tmp_path / 'small.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(DpdHeadword(id=1, lemma_1="dhamma", pos="masc"))
        session.add(SBS(id=1, discourses_example=EXAMPLE))
        session.commit()
    monkeypatch.setattr(script, "get_db_session", lambda path: Session(engine))
    monkeypatch.setattr(script, "pyperclip", MagicMock())

    def answer() -> str:
        with Session(engine) as gui2:
            row = gui2.get(SBS, 1)
            assert row is not None
            row.discourses_example = f"{EXAMPLE} nāma"
            gui2.commit()
        monkeypatch.setattr("builtins.input", lambda: "")
        return "y"

    monkeypatch.setattr("builtins.input", answer)
    g = script.GlobalVars()
    g.i, g.field, g.pass_no = g.db[0], FIELD, "pass2"
    g.bold_word, g.clean_bold_word = "<b>ddhammo</b>", "ddhammo"
    script.test7(g)
    with Session(engine) as session:
        row = session.get(SBS, 1)
        assert row is not None
        assert row.discourses_example == "evaṃ d<b>dhammo</b> ca <b>saṅgho</b> nāma"
