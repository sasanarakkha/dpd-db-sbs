"""A search or "Clear history" on the SBS page keeps the address on `/sbs`."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

APP_JS = Path("exporter/webapp/static/app.js")
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node is not installed")

# Runs the real app.js on a stubbed page and prints every address it writes.
HARNESS = """
const fs = require("fs");
const vm = require("vm");
const [appJs, pathname] = process.argv.slice(1);
const pushed = [];
const context = vm.createContext({
  console: { log() {} },
  document: { addEventListener() {}, getElementById: () => null },
  localStorage: { removeItem() {} },
  window: {
    location: { pathname },
    history: { pushState: (state, title, url) => pushed.push(url) },
  },
});
vm.runInContext(fs.readFileSync(appJs, "utf8"), context);
vm.runInContext(`
  appState.dpd.searchTerm = "dhamma";
  appState.bd.searchTerm1 = "kamma";
  appState.bd.searchTerm2 = "vipaka";
  appState.tt.searchTerm = "metta";
  for (const tab of ["dpd", "bd", "tt"]) {
    appState.activeTab = tab;
    updateURL();
  }
  clearHistory();
`, context);
process.stdout.write(JSON.stringify(pushed));
"""

QUERIES = {
    "dpd": "?tab=dpd&q=dhamma",
    "bd": "?tab=bd&q1=kamma&q2=vipaka&option=regex",
    "tt": "?tab=tt&q=metta&book=all&lang=P%C4%81%E1%B8%B7i",
}


def written_addresses(pathname: str) -> dict[str, str]:
    assert NODE is not None
    result = subprocess.run(
        [NODE, "-e", HARNESS, str(APP_JS), pathname],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    return dict(zip([*QUERIES, "clear"], json.loads(result.stdout), strict=True))


@pytest.mark.parametrize(
    ("pathname", "home"),
    [
        ("/sbs", "/sbs"),
        ("/sbs/", "/sbs"),
        ("/", "/"),
        ("/bd", "/"),
        ("/search_html", "/"),
        ("/sbsx", "/"),
    ],
)
def test_addresses_stay_on_the_current_home_page(pathname: str, home: str) -> None:
    expected = {tab: home + query for tab, query in QUERIES.items()}
    expected["clear"] = home
    assert written_addresses(pathname) == expected
