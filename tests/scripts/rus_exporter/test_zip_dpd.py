"""Tests that the DPD+<locale> release dictionaries hold the content they promise."""

import gzip
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock
from zipfile import ZipFile

import pytest

from exporter.jinja2_env import get_jinja2_env
from scripts.rus_exporter import zip_dpd as script

ROOT = Path(__file__).resolve().parents[3]

CONTENT = {
    "rus": "<th><a class=link>Русский</a><td>дхамма",
    "sbs": '<div id="sbs_sbs_example_dhamma">',
    "ta": "<th>தமிழ்<td>தம்மம்",
}


@pytest.fixture(autouse=True)
def printer(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    mock = MagicMock()
    monkeypatch.setattr(script, "pr", mock)
    return mock


def _paths(tmp_path: Path, text: str | None) -> SimpleNamespace:
    folder = tmp_path / "dpd"
    if text is not None:
        folder.mkdir()
        with gzip.open(folder / "dpd.dict.dz", "wt", encoding="utf-8") as file:
            file.write("<p>english</p>" * 100_000 + text)
    return SimpleNamespace(
        share_dir=tmp_path,
        dpd_goldendict_dir=folder,
        dpd_mdx_path=tmp_path / "dpd-mdict.mdx",
        dpd_mdd_path=tmp_path / "dpd-mdict.mdd",
    )


@pytest.mark.parametrize("locale", script.LOCALES)
def test_zips_dictionary_with_its_content(tmp_path: Path, locale: str) -> None:
    script.zip_goldendict(_paths(tmp_path, CONTENT[locale]), locale)  # type: ignore[arg-type]

    with ZipFile(tmp_path / f"dpd+{locale}-goldendict.zip") as zf:
        assert zf.namelist() == ["dpd.dict.dz"]


@pytest.mark.parametrize("locale", script.LOCALES)
def test_stops_on_plain_english_dictionary(tmp_path: Path, locale: str) -> None:
    with pytest.raises(SystemExit) as stop:
        script.zip_goldendict(_paths(tmp_path, "<p>dhamma</p>"), locale)  # type: ignore[arg-type]

    assert stop.value.code == 1
    assert not (tmp_path / f"dpd+{locale}-goldendict.zip").exists()


@pytest.mark.parametrize(
    "locale, text", [("rus", "<p>русский перевод</p>"), ("ta", "<p>தமிழ்</p>")]
)
def test_stops_when_only_word_lists_are_translated(
    tmp_path: Path, locale: str, text: str
) -> None:
    with pytest.raises(SystemExit):
        script.zip_goldendict(_paths(tmp_path, text), locale)  # type: ignore[arg-type]


def test_stops_without_goldendict_folder(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        script.zip_goldendict(_paths(tmp_path, None), "rus")  # type: ignore[arg-type]


def test_stops_without_mdict_files(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        script.zip_mdict(_paths(tmp_path, None), "rus")  # type: ignore[arg-type]


@pytest.mark.parametrize("locale", script.LOCALES)
def test_release_exports_with_the_sbs_exporter(locale: str) -> None:
    """Only main_sbs.py reads the show_*_data settings of the release profiles."""
    workflow = (ROOT / ".github/workflows/ru_release.yml").read_text(encoding="utf-8")
    step = re.search(
        rf"- name: Export GoldenDict & MDict for DPD \+ {locale.upper()}\n"
        rf".*?(?=- name:)",
        workflow,
        re.DOTALL,
    )

    assert step
    assert "exporter/goldendict/main_sbs.py" in step.group()


@pytest.mark.parametrize("show_sbs_data", [True, False])
def test_headword_shows_sbs_parts_only_with_sbs_data(show_sbs_data: bool) -> None:
    env = get_jinja2_env(str(ROOT / "exporter/goldendict/sbs_templates"))
    d = MagicMock()
    d.show_sbs_data = show_sbs_data
    d.sbs.class_anki = 7
    d.sbs_class_link = "class-link"
    d.needs_sbs_example_button = True
    html = env.get_template("dpd_headword_sbs.jinja").render(d=d)

    assert ("class-link" in html) is show_sbs_data
    assert ('data-target="sbs_sbs_example_' in html) is show_sbs_data
    assert ('id="sbs_sbs_example_' in html) is show_sbs_data
