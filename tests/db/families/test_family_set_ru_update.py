"""Golden-master tests for the AI-response cleanup helper in family_set_ru_update."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import tools.tools_for_ru_exporter
from db.families import family_set_ru_update as script
from db.families.family_set_ru_update import _clean_translated_lines
from db.models import Base, DpdHeadword

FIXTURE_PATH = Path(__file__).parent / "family_set_ru_update_fixtures.json"


@pytest.fixture(scope="module")
def fixtures() -> dict[str, dict[str, str]]:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "case",
    [
        "numbered_dot",
        "numbered_dot_space",
        "dash_prefix",
        "star_prefix",
        "bold_markdown",
        "bold_inline",
        "clean_line",
        "numbered_no_content",
        "leading_trailing_spaces",
        "combined_numbered_bold",
        "combined_dash_bold",
        "combined_star_bold",
        "not_numbered_mid",
        "not_dash_mid",
        "unicode_pali",
        "bold_around_number",
    ],
)
def test_clean_translated_lines_golden_master(
    fixtures: dict[str, dict[str, str]], case: str
) -> None:
    data = fixtures[case]
    result = _clean_translated_lines([data["input"]])
    assert result == [data["output"]], (
        f"Case {case!r}: input={data['input']!r} expected={data['output']!r} got={result[0]!r}"
    )


def test_clean_translated_lines_batch() -> None:
    """All lines in a batch are cleaned consistently."""
    inputs = ["1. слово", "- другое", "* третье"]
    result = _clean_translated_lines(inputs)
    assert result == ["слово", "другое", "третье"]


def test_clean_translated_lines_empty() -> None:
    assert _clean_translated_lines([]) == []


OLD_TSV = "verses\tстихи\r\nanimals\tживотные\r\n".encode()


def run_main(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    family_sets: list[str],
    answer: str,
) -> tuple[bytes, list[str]]:
    """Run main() on a small database and file; return the file and the prompts."""
    sets_ru_path = tmp_path / "sets_ru.tsv"
    sets_ru_path.write_bytes(OLD_TSV)
    prompts: list[str] = []

    class FakeAIManager:
        def request(self, prompt: str, prompt_sys: str) -> SimpleNamespace:
            prompts.append(prompt)
            return SimpleNamespace(content=answer)

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all(
            DpdHeadword(id=number, lemma_1=f"word {number}", family_set=family_set)
            for number, family_set in enumerate(family_sets, start=1)
        )
        session.commit()
        monkeypatch.setattr(script, "get_db_session", lambda _path: session)
        monkeypatch.setattr(
            script, "RuPaths", lambda: SimpleNamespace(sets_ru_path=sets_ru_path)
        )
        monkeypatch.setattr(
            tools.tools_for_ru_exporter.rupth, "sets_ru_path", sets_ru_path
        )
        monkeypatch.setattr(script, "AIManager", FakeAIManager)
        script.main()
    return sets_ru_path.read_bytes(), prompts


@pytest.mark.parametrize(
    ("answer", "saved"),
    [("монахи", "монахи"), ("**монахи**", "монахи")],
)
def test_main_adds_the_missing_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, answer: str, saved: str
) -> None:
    content, prompts = run_main(tmp_path, monkeypatch, ["monks; verses"], answer)
    expected = f"animals\tживотные\r\nmonks\t{saved}\r\nverses\tстихи\r\n"
    assert content == expected.encode()
    assert len(prompts) == 1
    assert "monks" in prompts[0]
    assert "verses" not in prompts[0]


@pytest.mark.parametrize("answer", ["монахи\nмонахини", ""])
def test_main_keeps_the_file_after_a_bad_answer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, answer: str
) -> None:
    content, prompts = run_main(tmp_path, monkeypatch, ["monks"], answer)
    assert content == OLD_TSV
    assert len(prompts) == 1


def test_main_asks_nothing_if_nothing_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    family_sets = ["verses", "animals", "+", " ", ""]
    content, prompts = run_main(tmp_path, monkeypatch, family_sets, "монахи")
    assert content == OLD_TSV
    assert prompts == []
