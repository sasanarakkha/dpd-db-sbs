"""RU and SBS help: headword language, Russian data, every credit and the citation."""

from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock

import pytest

from exporter.goldendict import export_help, export_help_ru, export_help_sbs
from tools.goldendict_exporter import DictEntry

MODULES = [export_help_ru, export_help_sbs]


def help_paths(tmp_path: Path) -> SimpleNamespace:
    files = {
        "abbreviations_tsv_path": (
            "abbrev\tmeaning\tpāli\texample\texplanation\tru_abbrev\tru_meaning\n"
            "adj\tadjective\tguṇa\tsundara\tnote\tприл\tприлагательное\n"
            "ptp\tparticiple\t\t\t\t\t\n"
        ),
        "abbreviations_other_tsv_path": (
            "abbreviation\tsource\tmeaning\tnotes\n"
            "AN\tPTS\tAnguttara\t\n"
            "AN\tCST\tAṅguttaranikāya\ta note\n"
        ),
        "help_tsv_path": (
            "help\tmeaning\tru_help\tru_meaning\n"
            "grammar\tabout grammar\tграмматика\tо грамматике\n"
        ),
        "thanks_tsv_path": (
            "category\twho\twhere\twhat\n"
            "Teachers\t\t\tthose who taught\n"
            "\tFirst Person\tSomewhere\thelped\n"
            "Places\t\t\tthose who hosted\n"
            "\tMiddle Person\tElsewhere\thelped\n"
            "\tLast Person\tNowhere\thelped\n"
        ),
        "bibliography_tsv_path": (
            "category\tsurname\tfirstname\tyear\ttitle\tcity\tpublisher\tsite\n"
            "Grammars\t\t\t\t\t\t\t\n"
            "\tFirst Author\tA\t2001\tOne\t\t\t\n"
            "Dictionaries\t\t\t\t\t\t\t\n"
            "\tMiddle Author\tB\t2002\tTwo\t\t\t\n"
            "\tLast Author\tC\t2003\tThree\t\t\t\n"
        ),
    }
    paths = SimpleNamespace()
    for name, text in files.items():
        file = tmp_path / f"{name}.tsv"
        file.write_text(text, encoding="utf-8")
        setattr(paths, name, file)
    return paths


@pytest.fixture(autouse=True)
def version(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(export_help, "config_read", lambda *_: "v0.4.20260905")


def build(
    module: ModuleType, tmp_path: Path, show_ru_data: bool = False
) -> list[DictEntry]:
    paths = help_paths(tmp_path)
    if module is export_help_ru:
        entries, _ = module.generate_help_html(
            MagicMock(), SimpleNamespace(), paths, show_ru_data
        )
    else:
        entries, _ = module.generate_help_html(MagicMock(), paths, show_ru_data)
    return entries


def html_of(entries: list[DictEntry], word: str) -> str:
    found = [entry for entry in entries if entry.word == word]
    assert len(found) == 1
    return found[0].definition_html


@pytest.mark.parametrize("module", MODULES)
def test_thanks_shows_everyone_in_closed_lists(
    module: ModuleType, tmp_path: Path
) -> None:
    html = html_of(build(module, tmp_path), "thanks")

    for person in ("First Person", "Middle Person", "Last Person"):
        assert person in html
    assert html.count("<ul>") == html.count("</ul>") == 2


@pytest.mark.parametrize("module", MODULES)
def test_bibliography_shows_every_author_in_closed_lists(
    module: ModuleType, tmp_path: Path
) -> None:
    html = html_of(build(module, tmp_path), "bibliography")

    for author in ("First Author", "Middle Author", "Last Author"):
        assert author in html
    assert html.count("<ul>") == html.count("</ul>") == 2


@pytest.mark.parametrize("module", MODULES)
def test_help_has_one_cite_entry(module: ModuleType, tmp_path: Path) -> None:
    entries = build(module, tmp_path)

    cite = [entry for entry in entries if entry.word == "cite"]
    assert len(cite) == 1
    assert cite[0].synonyms == [
        "dpd cite",
        "cite",
        "citation",
        "how to cite",
        "version",
    ]
    assert "v0.4.20260905" in cite[0].definition_html
    assert "https://doi.org/10.5281/zenodo.22979413" in cite[0].definition_html


@pytest.mark.parametrize("module", MODULES)
def test_other_abbreviations_use_the_upstream_template(
    module: ModuleType, tmp_path: Path
) -> None:
    html = html_of(build(module, tmp_path), "AN")

    for text in ("PTS", "Anguttara", "CST", "Aṅguttaranikāya", "a note"):
        assert text in html


def test_russian_header_wins_over_upstream(tmp_path: Path) -> None:
    entries = build(export_help_ru, tmp_path)

    for word in ("прил", "грамматика", "thanks", "AN"):
        assert "Электронный Словарь Пали" in html_of(entries, word)


@pytest.mark.parametrize("module", MODULES)
def test_help_size_is_filled_in(module: ModuleType, tmp_path: Path) -> None:
    paths = help_paths(tmp_path)
    args = (SimpleNamespace(), paths) if module is export_help_ru else (paths,)

    _, sizes = module.generate_help_html(MagicMock(), *args)

    assert sizes["help"] > 0


@pytest.mark.parametrize(
    "module, headword", [(export_help_ru, "прил"), (export_help_sbs, "adj")]
)
def test_abbreviation_columns_are_not_mixed_up(
    module: ModuleType, headword: str, tmp_path: Path
) -> None:
    html = html_of(build(module, tmp_path), headword)

    values = ["adjective", "guṇa", "sundara", "note"]
    positions = [html.find(f"<td>{value}") for value in values]
    assert -1 not in positions
    assert positions == sorted(positions)


@pytest.mark.parametrize(
    "module, headwords",
    [
        (export_help_ru, ["прил", "ptp", "грамматика"]),
        (export_help_sbs, ["adj", "ptp", "grammar"]),
    ],
)
def test_headwords_are_in_the_right_language(
    module: ModuleType, headwords: list[str], tmp_path: Path
) -> None:
    entries = build(module, tmp_path)

    assert [entry.word for entry in entries[:3]] == headwords


@pytest.mark.parametrize("show_ru_data", [False, True])
def test_sbs_shows_russian_only_on_request(show_ru_data: bool, tmp_path: Path) -> None:
    entries = build(export_help_sbs, tmp_path, show_ru_data)

    assert ("прилагательное" in html_of(entries, "adj")) is show_ru_data
    assert "о грамматике" not in html_of(entries, "grammar")


def test_russian_help_always_shows_russian(tmp_path: Path) -> None:
    entries = build(export_help_ru, tmp_path, show_ru_data=False)

    assert "прилагательное" in html_of(entries, "прил")
    assert "о грамматике" in html_of(entries, "грамматика")
