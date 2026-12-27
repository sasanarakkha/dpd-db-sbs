"""RU and SBS help: every credit is shown, and the citation entry exists."""

from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest

from exporter.goldendict import export_help_ru, export_help_sbs
from tools.paths import ProjectPaths
from tools.paths_ru import RuPaths

MODULES = [export_help_ru, export_help_sbs]


def help_paths(tmp_path: Path) -> Any:
    thanks = tmp_path / "thanks.tsv"
    thanks.write_text(
        "category\twho\twhere\twhat\n"
        "Teachers\t\t\tthose who taught\n"
        "\tFirst Person\tSomewhere\thelped\n"
        "Places\t\t\tthose who hosted\n"
        "\tMiddle Person\tElsewhere\thelped\n"
        "\tLast Person\tNowhere\thelped\n",
        encoding="utf-8",
    )
    bibliography = tmp_path / "bibliography.tsv"
    bibliography.write_text(
        "category\tsurname\tfirstname\tyear\ttitle\tcity\tpublisher\tsite\n"
        "Grammars\t\t\t\t\t\t\t\n"
        "\tFirst Author\tA\t2001\tOne\t\t\t\n"
        "Dictionaries\t\t\t\t\t\t\t\n"
        "\tMiddle Author\tB\t2002\tTwo\t\t\t\n"
        "\tLast Author\tC\t2003\tThree\t\t\t\n",
        encoding="utf-8",
    )
    return SimpleNamespace(thanks_tsv_path=thanks, bibliography_tsv_path=bibliography)


@pytest.mark.parametrize("module", MODULES)
def test_thanks_shows_everyone_in_closed_lists(
    module: ModuleType, tmp_path: Path
) -> None:
    html = module.add_thanks(help_paths(tmp_path), "")[0].definition_html

    for person in ("First Person", "Middle Person", "Last Person"):
        assert person in html
    assert html.count("<ul>") == html.count("</ul>") == 2


@pytest.mark.parametrize("module", MODULES)
def test_bibliography_shows_every_author_in_closed_lists(
    module: ModuleType, tmp_path: Path
) -> None:
    html = module.add_bibliography(help_paths(tmp_path), "")[0].definition_html

    for author in ("First Author", "Middle Author", "Last Author"):
        assert author in html
    assert html.count("<ul>") == html.count("</ul>") == 2


def test_russian_help_has_one_cite_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        export_help_ru, "config_read", lambda *_: "v0.4.20260905", raising=False
    )

    entries, _ = export_help_ru.generate_help_html(
        MagicMock(), ProjectPaths(), RuPaths()
    )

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
