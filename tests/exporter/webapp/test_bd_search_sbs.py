"""Bold search answers in English on the SBS page and in Russian elsewhere."""

import json
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import tools.bold_definitions_search as bold_search
from exporter.webapp.main_ru import BD_DISPLAY_LIMIT, app

APP_JS = Path("exporter/webapp/static/app.js")
NODE = shutil.which("node")
CYRILLIC = re.compile("[а-яё]", re.IGNORECASE)
PARAMS = {"q1": "dhamma", "q2": "text", "option": "plain"}

# Runs a bold search in the real app.js on a stubbed page and prints its address.
HARNESS = """
const fs = require("fs");
const vm = require("vm");
const [appJs, pathname] = process.argv.slice(1);
const fetched = [];
const context = vm.createContext({
  console: { log() {} },
  document: { addEventListener() {}, getElementById: () => null },
  fetch: (url) => { fetched.push(url); return new Promise(() => {}); },
  window: { location: { pathname } },
});
vm.runInContext(fs.readFileSync(appJs, "utf8"), context);
vm.runInContext(`
  appState.activeTab = "bd";
  appState.bd.searchTerm1 = "kamma";
  performSearch();
`, context);
process.stdout.write(JSON.stringify(fetched));
"""


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def give_rows(monkeypatch: pytest.MonkeyPatch, count: int) -> None:
    def search(*args: object, **kwargs: object) -> list[SimpleNamespace]:
        return [
            SimpleNamespace(
                bold="dhamma",
                bold_end="",
                ref_code="VINa",
                commentary="some text",
                nikaya="nikaya",
                book="book",
                title="title",
                subhead="subhead",
            )
            for _ in range(count)
        ]

    monkeypatch.setattr(bold_search.BoldDefinitionsSearchManager, "search", search)


@pytest.mark.parametrize(
    ("count", "sbs_message", "ru_message"),
    [
        (0, "<b>0</b> results found", "<b>0</b> результатов найдено"),
        (2, "<b>2</b> results found", "<b>2</b> результатов найдено"),
        (
            BD_DISPLAY_LIMIT + 1,
            "<b>100+</b> results found",
            "<b>100+</b> результатов найдено",
        ),
    ],
)
def test_each_page_answers_in_its_own_language(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    count: int,
    sbs_message: str,
    ru_message: str,
) -> None:
    give_rows(monkeypatch, count)

    sbs = client.get("/sbs/bd_search", params=PARAMS)
    assert sbs.status_code == 200
    assert sbs_message in sbs.text
    assert not CYRILLIC.search(sbs.text)

    ru = client.get("/bd_search", params=PARAMS)
    assert ru.status_code == 200
    assert ru_message in ru.text


def test_sbs_search_highlights_the_second_term(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    give_rows(monkeypatch, 1)

    response = client.get("/sbs/bd_search", params=PARAMS)

    assert "<span class='hi'>text</span>" in response.text


@pytest.mark.skipif(NODE is None, reason="Node is not installed")
@pytest.mark.parametrize(
    ("pathname", "route"),
    [
        ("/sbs", "/sbs/bd_search"),
        ("/sbs/", "/sbs/bd_search"),
        ("/", "/bd_search"),
        ("/bd", "/bd_search"),
    ],
)
def test_page_calls_its_own_bold_search(pathname: str, route: str) -> None:
    assert NODE is not None
    result = subprocess.run(
        [NODE, "-e", HARNESS, str(APP_JS), pathname],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert json.loads(result.stdout) == [f"{route}?q1=kamma&q2=&option=regex"]
