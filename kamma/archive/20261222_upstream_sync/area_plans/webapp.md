# Area plan: webapp

Range `ee38f7a84781d8758ce0633822e8660ec31169d9..8dd95f5c096465faea2bcfb9121b76b18268f52c`.
Assumes the pull is done and the infra plan has run (`db/models.py`, `tools/`).
Decisions: `dynamic_plan.md`; evidence: `findings/webapp.md`.

**Order:** items 1-8 `sync-fast`, then 9-14 `sync-pro`. Item 1 must be done before the variants exporter runs.
Items 9-12 depend on each other: do not run the webapp between them.

**Not in this plan:** `static/home.js` and `static/db_query.js` are pulled verbatim. The existing problems in findings
section 7 stay as they are.

**Checked while planning:** every literal anchor below occurs exactly once, and the edits were applied to
copies: Python formatting is clean, the templates compile, and 19/21/22/25/34 variant rows render correctly.

**Union types:** none changed.

## Live database safety

`DPD_GUI2_ROLE=contributor-server` makes `db/db_helpers.py` set `PRAGMA query_only = ON` on every connection.
Tested: a write fails with "attempt to write a readonly database". Always use it for anything that imports
`main.py` or `main_ru.py`. Do not use `sqlite3 -readonly dpd.db` when `dpd.db-shm` is missing: it fails to open.

| Command | Opens live dpd.db |
|---|---|
| ruff, pyright, pyrefly, `node --check`, grep | no |
| test_shadow_parity, test_namespace_isolation, test_template_syntax, test_dead_templates | no |
| Group B upstream template tests (item 14) | no |
| `render_check.py`, test_dps_webapp_observability, test_lazy_panels, test_db_query, test_site_files | yes, writes blocked by the variable |

Importing either app rewrites `static/dpd.css` from `identity/css`; after the pull the content is identical.

## Literal items

- [x] **1. `sync-fast`** data_classes.py: `VariantData` gains `fold`, `rows_shown`, `row_count`, `folded`. The variants exporter needs this, so it goes first.

File `exporter/webapp/data_classes.py`

Replace:

````python
class VariantData:
    def __init__(self, result: Lookup):
        self.headword = result.lookup_key
        self.variants = result.variant_unpack
        self.app_name = "dpdict.net"
        self.date = year_month_day_dash()
````

with:

````python
class VariantData:
    # A long list shows its first rows, and a button shows the rest.
    # Only lists at least twice this long fold, so a few rows are never hidden.
    rows_shown = 10

    def __init__(self, result: Lookup, fold: bool = False):
        self.headword = result.lookup_key
        self.variants = result.variant_unpack
        self.app_name = "dpdict.net"
        self.date = year_month_day_dash()
        self.row_count = sum(
            len(entries)
            for books in self.variants.values()
            for entries in books.values()
        )
        # Folded rows stay hidden unless the page has the button's click code,
        # so only callers that have it ask for the fold.
        self.folded = fold and self.row_count >= 2 * self.rows_shown
````

Verify: `uv run ruff check exporter/webapp/data_classes.py && uv run pyright exporter/webapp/data_classes.py`

Structural refactor: constructor signature only; items 2 and 3 carry it to the shadows.

- [x] **2. `sync-fast`** data_classes_ru.py: the same class

File `exporter/webapp/data_classes_ru.py`

Replace:

````python
class VariantData:
    def __init__(self, result: Lookup):
        self.headword = result.lookup_key
        self.variants = result.variant_unpack
        self.app_name = "dpdict.net"
        self.date = year_month_day_dash()
````

with:

````python
class VariantData:
    # A long list shows its first rows, and a button shows the rest.
    # Only lists at least twice this long fold, so a few rows are never hidden.
    rows_shown = 10

    def __init__(self, result: Lookup, fold: bool = False):
        self.headword = result.lookup_key
        self.variants = result.variant_unpack
        self.app_name = "dpdict.net"
        self.date = year_month_day_dash()
        self.row_count = sum(
            len(entries)
            for books in self.variants.values()
            for entries in books.values()
        )
        # Folded rows stay hidden unless the page has the button's click code,
        # so only callers that have it ask for the fold.
        self.folded = fold and self.row_count >= 2 * self.rows_shown
````

Verify: `uv run ruff check exporter/webapp/data_classes_ru.py && uv run pyright exporter/webapp/data_classes_ru.py`

Structural refactor: same signature change as item 1.

- [x] **3. `sync-fast`** toolkit_ru.py: `fold_variants`

File `exporter/webapp/toolkit_ru.py`

Replace:

````python
    ascii_to_unicode_dict,
) -> tuple[str, str]:
````

with:

````python
    ascii_to_unicode_dict,
    fold_variants: bool = False,
) -> tuple[str, str]:
````

Replace:

````python
                                d = VariantData(lookup_result)
````

with:

````python
                                d = VariantData(lookup_result, fold=fold_variants)
````

Verify: `uv run ruff check exporter/webapp/toolkit_ru.py && uv run pyright exporter/webapp/toolkit_ru.py`

Structural refactor: signature only.

- [x] **4. `sync-fast`** test_shadow_parity.py: whitelist what main_ru.py skips on purpose

File `tests/test_shadow_parity.py`

Replace:

````python
            "tools.translit.auto_translit_to_roman",
        ],
        "functions": [
            "home_page",
````

with:

````python
            "tools.translit.auto_translit_to_roman",
            # 2026-12-22 sync: facts about dpdict.net, not true of ru.dpdict.net.
            "exporter.webapp.site_facts.JSON_LD",
            "exporter.webapp.site_facts.LLMS_TXT",
        ],
        "functions": [
            "llms_txt",
            "home_page",
````

Verify: `uv run ruff check tests/test_shadow_parity.py`

Structural refactor: none found.

- [x] **5. `sync-fast`** variant.html, RU and SBS: folding. RU also gets the plural macro and the RU docs link.

File `exporter/webapp/ru_templates/variant.html`

Replace:

````html
<h3 class="dpd" id="variants: {{ d.headword|safe }}">
````

with:

````html
{% macro ru_plural(n, one, few, many) -%}
{%- if n % 10 == 1 and n % 100 != 11 -%}{{ one }}
{%- elif n % 10 in [2, 3, 4] and n % 100 not in [12, 13, 14] -%}{{ few }}
{%- else -%}{{ many }}{%- endif -%}
{%- endmacro %}
<h3 class="dpd" id="variants: {{ d.headword|safe }}">
````

Replace:

````html
        {% set old_corpus = None %}
````

with:

````html
        {# rows past the first few of a folded list start hidden, see dpd.js #}
        {% set row = namespace(n=0) %}
        {% set old_corpus = None %}
````

Replace:

````html
        <tr>
            <td colspan="4">
````

with:

````html
        <tr{% if d.folded and row.n >= d.rows_shown %} class="variant-more hidden"{% endif %}>
            <td colspan="4">
````

Replace:

````html
        <tr>
            <td>{{ corpus }}</td>
````

with:

````html
        <tr{% if d.folded and row.n >= d.rows_shown %} class="variant-more hidden"{% endif %}>
            <td>{{ corpus }}</td>
````

Replace:

````html
            <td>{{ data4[1] }}</td>
        </tr>
````

with:

````html
            <td>{{ data4[1] }}</td>
        </tr>
        {% set row.n = row.n + 1 %}
````

Replace:

````html
    </table>
    <p class="dpd-footer">
````

with:

````html
    </table>
    {% if d.folded %}
    {% set show_all %}показать {{ d.row_count }} {{ ru_plural(d.row_count, "отличную форму", "отличные формы", "отличных форм") }}{% endset %}
    <p>
        <button type="button" class="variants-more dpd-link" aria-expanded="false"
            data-more="{{ show_all }}" data-less="свернуть">{{ show_all }}</button>
    </p>
    {% endif %}
    <p class="dpd-footer">
````

Replace:

````html
https://digitalpalidictionary.github.io/features/variants/
````

with:

````html
https://devamitta.github.io/dpd.rus/features/variants/
````

File `exporter/webapp/sbs_templates/variant.html`

Replace:

````html
        {% set old_corpus = None %}
````

with:

````html
        {# rows past the first few of a folded list start hidden, see dpd.js #}
        {% set row = namespace(n=0) %}
        {% set old_corpus = None %}
````

Replace:

````html
        <tr>
            <td colspan="4">
````

with:

````html
        <tr{% if d.folded and row.n >= d.rows_shown %} class="variant-more hidden"{% endif %}>
            <td colspan="4">
````

Replace:

````html
        <tr>
            <td>{{ corpus }}</td>
````

with:

````html
        <tr{% if d.folded and row.n >= d.rows_shown %} class="variant-more hidden"{% endif %}>
            <td>{{ corpus }}</td>
````

Replace:

````html
            <td>{{ data4[1] }}</td>
        </tr>
````

with:

````html
            <td>{{ data4[1] }}</td>
        </tr>
        {% set row.n = row.n + 1 %}
````

Replace:

````html
    </table>
    <p class="dpd-footer">
````

with:

````html
    </table>
    {% if d.folded %}
    <p>
        <button type="button" class="variants-more dpd-link" aria-expanded="false"
            data-more="show all {{ d.row_count }} variants" data-less="show fewer">show all {{ d.row_count }} variants</button>
    </p>
    {% endif %}
    <p class="dpd-footer">
````

Verify: `grep -c 'variant-more hidden' exporter/webapp/ru_templates/variant.html exporter/webapp/sbs_templates/variant.html   # expect 2 and 2`

Structural refactor: none found.

- [x] **6. `sync-fast`** dpd_headword.html, RU and SBS: ePitaka and SC Now; SBS also loses the unused second sets block.

File `exporter/webapp/ru_templates/dpd_headword.html`

Replace:

````html
        <!-- page numbers -->
````

with:

````html
        {% if d.su.epitaka_link %}
        <tr>
            <th>
                ePitaka
            </th>
            <td>
                <a href="{{ d.su.epitaka_link }}">Открыть в ePitaka</a>
            </td>
        </tr>
        {% endif %}

        <!-- page numbers -->
````

Replace:

````html
                {% if d.su.sc_voice_link %}
````

with:

````html
                {% if d.su.sc_now_link %}
                <a href="{{ d.su.sc_now_link }}" target="_blank">SC Now</a><br>
                {% endif %}
                {% if d.su.sc_voice_link %}
````

File `exporter/webapp/sbs_templates/dpd_headword.html`

Replace:

````html
        {% if d.su.cst_code %}
        <tr>
            <th>
                TipitakaPali.org
````

with:

````html
        {% if d.su.epitaka_link %}
        <tr>
            <th>
                ePitaka
            </th>
            <td>
                <a href="{{ d.su.epitaka_link }}">Open in ePitaka</a>
            </td>
        </tr>
        {% endif %}

        {% if d.su.cst_code %}
        <tr>
            <th>
                TipitakaPali.org
````

Replace:

````html
        {% if d.su.sc_voice_link %}
````

with:

````html
        {% if d.su.sc_now_link %}
        <tr>
            <th>
                SC Now
            </th>
            <td>
                <a href="{{ d.su.sc_now_link }}" target="_blank">{{
                    d.su.sc_now_link }}</a>
            </td>
        </tr>
        {% endif %}

        {% if d.su.sc_voice_link %}
````

Delete this block:

````html
    {% endif %} {% if d.i.needs_sets_button %}
    <div id="sets_{{d.i.lemma_1_}}" class="dpd content hidden">
        {% for f in d.fs %} {% if loop.index0 == 0 %}
        <p class="heading underlined">{% else %}</p>

        <p class="heading underlined overlined">
            {% endif %}
            <b>{{d.i.lemma_clean}}</b>
            belongs to the set of
            <b>{{f.set}}</b>
        </p>
        {{f.html|safe}} {% endfor %}
    </div>
````

Verify: `grep -c 'epitaka_link\|sc_now_link' exporter/webapp/ru_templates/dpd_headword.html exporter/webapp/sbs_templates/dpd_headword.html   # expect 4 and 5; and: grep -c 'id="sets_' exporter/webapp/sbs_templates/dpd_headword.html   # expect 0`

Structural refactor: dead block removal in SBS (RU never had it).

- [x] **7. `sync-fast`** Summary arrows: hide the second link from screen readers and the Tab key (24 files)

Run exactly:

````bash
sed -i '' 's|">►</a>|" aria-hidden="true" tabindex="-1">►</a>|' \
  exporter/webapp/ru_templates/abbreviations_other_summary.html \
  exporter/webapp/ru_templates/abbreviations_summary.html \
  exporter/webapp/ru_templates/deconstructor_summary.html \
  exporter/webapp/ru_templates/dpd_summary.html \
  exporter/webapp/ru_templates/grammar_summary.html \
  exporter/webapp/ru_templates/help_summary.html \
  exporter/webapp/ru_templates/manual_variant_summary.html \
  exporter/webapp/ru_templates/root_summary.html \
  exporter/webapp/ru_templates/rpd_summary.html \
  exporter/webapp/ru_templates/see_summary.html \
  exporter/webapp/ru_templates/spelling_summary.html \
  exporter/webapp/ru_templates/variant_summary.html \
  exporter/webapp/sbs_templates/abbreviations_other_summary.html \
  exporter/webapp/sbs_templates/abbreviations_summary.html \
  exporter/webapp/sbs_templates/deconstructor_summary.html \
  exporter/webapp/sbs_templates/dpd_summary.html \
  exporter/webapp/sbs_templates/epd_summary.html \
  exporter/webapp/sbs_templates/grammar_summary.html \
  exporter/webapp/sbs_templates/help_summary.html \
  exporter/webapp/sbs_templates/manual_variant_summary.html \
  exporter/webapp/sbs_templates/root_summary.html \
  exporter/webapp/sbs_templates/see_summary.html \
  exporter/webapp/sbs_templates/spelling_summary.html \
  exporter/webapp/sbs_templates/variant_summary.html
````

Verify: `grep -l 'aria-hidden="true" tabindex="-1">►</a>' exporter/webapp/ru_templates/*_summary.html exporter/webapp/sbs_templates/*_summary.html | wc -l`   (expect 24). Run the sed once only.

Structural refactor: none found.

- [x] **8. `sync-fast`** New `welcome.html` in both folders, and the render check script

Create `exporter/webapp/ru_templates/welcome.html`:

````html
<p class="message">{{ site.description }}</p>
<p class="message">Ищите слова на пали или русском языке выше, используя символы <b>Unicode</b> или <b>Velthuis</b>.</p>
<p class="message"><b>Дважды щелкните</b> на любое слово, чтобы найти его.</p>
<p class="message">Настройте <b>параметры</b> в соответствии с вашими предпочтениями.</p>
<p class="message"><b>Обновите</b> страницу, если у вас возникли какие-либо проблемы.</p>
<p class="message">
    <a href="https://devamitta.github.io/dpd.rus/webapp/" target="_blank">Нажмите здесь</a>,
    чтобы узнать больше о данном веб-сайте, или
    <a href="https://devamitta.github.io/dpd.rus/" target="_blank">больше информации</a>
    о DPD в целом.
</p>
<p class="message">Начните с <b>двойного щелчка</b> по любому слову в списке ниже:</p>
<p class="message">atthi kāmarāgapariyuṭṭhitena peace kar gacchatīti Root ✓</p>
````

Create `exporter/webapp/sbs_templates/welcome.html`:

````html
<p class="message">{{ site.description }}</p>
<p class="message">Search for Pāḷi or English words above using <b>Unicode</b> or <b>Velthuis</b> characters.</p>
<p class="message"><b>Double click</b> on any word to search for it.</p>
<p class="message">Adjust the <b>settings</b> to suit your preferences.</p>
<p class="message"><b>Refresh</b> the page if you experience any problems.</p>
<p class="message">
    <a href="https://sasanarakkha.github.io/study-tools/dict/sbs-pali-dictionary" target="_blank">Click here</a>
    for more details about this website or
    <a href="https://docs.dpdict.net/" target="_blank">more information</a>
    about DPD in general.
</p>
<p class="message">Start by <b>double clicking</b> on any word in the list below:</p>
<p class="message">atthi kāmarāgapariyuṭṭhitena peace kar gacchatīti Root ✓</p>
````

Create `temp/sync_webapp/render_check.py` (temporary; item 14 deletes it):

````python
"""Render check for the RU and SBS webapp pages. Opens dpd.db with writes blocked."""

import os

os.environ["DPD_GUI2_ROLE"] = "contributor-server"  # db_helpers: PRAGMA query_only

import re
from collections import Counter
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import text

import exporter.webapp.main_ru as m
from db.models import DpdHeadword, Lookup
from exporter.webapp import data_classes, data_classes_ru

client = TestClient(m.app)
failed: list[str] = []


def check(name: str, ok: object) -> None:
    if not ok:
        failed.append(name)


def ids(html: str) -> list[str]:
    return re.findall(r'\bid="([^"{]+)"', html)


with m.get_db() as db:
    assert db.execute(text("PRAGMA query_only")).scalar() == 1, "db is writable: stop"

upstream_ids = set(ids(Path("exporter/webapp/templates/home.html").read_text()))
columns = len(DpdHeadword.__table__.columns)

for path in ("/", "/sbs"):
    page = client.get(path)
    html = page.text
    check(f"{path} status", page.status_code == 200)
    check(f"{path} missing ids {sorted(upstream_ids - set(ids(html)))}", upstream_ids <= set(ids(html)))
    check(f"{path} repeated ids", max(Counter(ids(html)).values()) == 1)
    assets = re.findall(r'static/([\w.]+\.(?:js|css))(?:\?v=([0-9a-f]+))?"', html)
    check(f"{path} 12 assets, one version", len(assets) == 12 and len({v for _, v in assets}) == 1 and assets[0][1])
    cached = client.get(f"/static/home.js?v={assets[0][1]}").headers.get("cache-control", "")
    check(f"{path} immutable cache", "immutable" in cached)
    check(f"{path} description", re.search(r'window\.DPD_DESCRIPTION = "[^"]{20,}', html))
    check(f"{path} meta description", re.search(r'<meta name="description" content="[^"]{20,}', html))
    check(f"{path} no dpdict.net facts", not re.search(r'rel="canonical"|og:url|ld\+json|rss\.xml', html))
    check(f"{path} welcome", html.count('<p class="message">') == 8)
    check(f"{path} query fields", html.count('class="dq-column"') == columns)
    deep = client.get(path, params={"q": "dhamma"}).text
    check(f"{path} deep link", 'class="search-pending"' in deep and '<p class="message">' not in deep)
    check(f"{path} no pending class", 'class="search-pending"' not in html)

ru_home = client.get("/").text
for phrase in ("Запрос к базе данных", "Поиск статей DPD по их содержимому", "+ фильтр", "экспорт TSV"):
    check(f"RU text {phrase}", phrase in ru_home)
check("RU links to RU docs", "docs.dpdict.net" not in ru_home)

for prefix, open_text in (("", "Открыть в ePitaka"), ("/sbs", "Open in ePitaka")):
    route = f"{prefix}/search_json"
    eager = client.get(route, params={"q": "dhamma"}).json()
    lazy = client.get(route, params={"q": "dhamma", "lazy": "1"}).json()
    shell = lazy["dpd_html"]
    for panel, contents in lazy.get("panels", {}).items():
        shell = re.sub(rf'(<div\b[^>]*\bid="{re.escape(panel)}"[^>]*>)', lambda t: t.group(1) + contents, shell, count=1)
    check(f"{route} lazy panels", len(lazy.get("panels", {})) > 100 and "panels" not in eager)
    check(f"{route} refilled = eager", shell == eager["dpd_html"])
    arrows = re.findall(r"<a\b[^>]*>►</a>", eager["summary_html"])
    check(f"{route} arrows", arrows and all('aria-hidden="true"' in a for a in arrows))
    sutta = client.get(route, params={"q": "dutiyamettāsutta"}).json()["dpd_html"]
    check(f"{route} ePitaka", f'"epitaka://sutta?code=an4.126">{open_text}</a>' in sutta)
    check(f"{route} SC Now", "https://suttacentral.now/an4.126/en/sujato" in sutta)
    check(f"{prefix}/gd", client.get(f"{prefix}/gd", params={"search": "dhamma"}).status_code == 200)
check("/sbs/search_html", client.get("/sbs/search_html", params={"q": "dhamma"}).status_code == 200)


def variants(module, templates, n: int) -> str:
    # made-up rows: lookup.variant can be empty in the local database
    row = Lookup()
    row.lookup_key = "x"
    row.variant_pack({"CST": {"book": [["context", "form"]] * n}})
    try:
        d = module.VariantData(row, fold=True)
    except TypeError:
        return ""
    return templates.get_template("variant.html").render(d=d)


for n, label in ((21, "показать 21 отличную форму"), (22, "показать 22 отличные формы"), (25, "показать 25 отличных форм")):
    html = variants(data_classes_ru, m.templates_ru, n)
    check(f"RU variants {n}", html.count(label) == 2 and html.count("variant-more hidden") == n - 10)
check("SBS variants", variants(data_classes, m.templates_sbs, 25).count("show all 25 variants") == 2)
check("short list whole", "variants-more" not in (variants(data_classes_ru, m.templates_ru, 19) or "variants-more"))

query = {"field": "lemma_1", "search": "starts_with", "value": "dhamma", "logic": "and", "columns": "id,lemma_1", "limit": 5}
found = client.get("/dq_search", params=query)
check("/dq_search", found.status_code == 200 and len(found.json()["rows"]) == 5 and found.json()["more"])
check("/robots.txt", client.get("/robots.txt").status_code == 200)
check("/llms.txt skipped", client.get("/llms.txt").status_code == 404)

print("\n".join(f"FAIL {name}" for name in failed) or "all render checks passed")
raise SystemExit(bool(failed))
````

Verify: `ls exporter/webapp/ru_templates/welcome.html exporter/webapp/sbs_templates/welcome.html temp/sync_webapp/render_check.py`. Do not run the script yet; it must fail until item 12.

Structural refactor: none found.

## Difficult items

- [x] **9. `sync-pro`** `exporter/webapp/static/app.js`: 3-way merge

Base is `git show ee38f7a84781d8758ce0633822e8660ec31169d9:exporter/webapp/static/app.js`, upstream is the same path at
`8dd95f5c096465faea2bcfb9121b76b18268f52c`. Put both in `temp/sync_webapp/` and use `git merge-file`. Expect exactly 2 conflicts:
1. Search request: keep the local `searchUrl` choice (`/sbs/search_json` when the page language is `en`) and add
   upstream's `&lazy=1&fold=1`.
2. Start message: keep the local en/ru branches and their links. The first line of each branch becomes upstream's
   `<p class="message">${window.DPD_DESCRIPTION}</p>`, spelled exactly so; an upstream test looks for it.

Everything else is upstream's, including `render(keepForm)`, request tracking, panels, ṃ/ṁ handling and tab keyboard support.
Check that `language` is declared before use in `performSearch` and `render`.

Verify: `node --check exporter/webapp/static/app.js`; `grep -c 'DPD_DESCRIPTION' exporter/webapp/static/app.js` (expect 2);
`grep -c '<<<<<<<\|>>>>>>>' exporter/webapp/static/app.js` (expect 0).

Structural refactor: yes, inside this file only (`render`, `startRequest`, `cancelRequests`). It has no shadow.

- [x] **10. `sync-pro`** `exporter/webapp/main_ru.py`

Mirror upstream `main.py`:
- `/search_json` and `/sbs/search_json`: `lazy` and `fold` parameters, `split_hidden_panels` when lazy.
- `fold_variants=True` on `/sbs/search_html`, `/gd`, `/sbs/gd`; `fold_variants=fold` on both JSON routes.
- `static_files` variable, `webapp_asset_version` with upstream's 12 files, `static_files.asset_version`. **Compute it after
  `css_manager.update_webapp_css()`**, so the template globals block moves below that call, as in upstream.
- `/dq_search` as upstream, one route for RU and SBS. It is not added to `LOOKUP_PATHS`.
- `/robots.txt` as upstream, before the `/{headword_id}` route.
- Globals on **both** `templates_ru` and `templates_sbs`: `show_tbw`, `webapp_asset_version`, the four `dq_*` values, `site`.
  - SBS `site`: upstream `SITE_FACTS`.
  - RU `site`: a new constant `SITE_FACTS_RU` in this file with `name` = `Электронный Словарь Пали` and `description` =
    `Электронный словарь пали (DPD) — бесплатный словарь языка пали с русским переводом: корни, разбор составных слов, словоформы и примеры из Палийского канона.`

Do not port: `/llms.txt`, `JSON_LD`, `site_json_ld`, `canonical_url`.
Keep: every RU/SBS route, both template sets, `make_headwords_clean_set_ru`, `translit_ru`, Russian messages in
`db_search_bd`, `127.0.0.1`.

Verify: ruff, pyright and pyrefly from item 14 group A.

Structural refactor: yes, the moved globals block described above.

- [x] **11. `sync-pro`** `exporter/webapp/sbs_templates/home.html`

3-way merge as in item 9 with upstream `exporter/webapp/templates/home.html`; expect 3 conflicts. Take all of upstream's change:
prepaint script, `search-pending` class, `id="settings-pane"`, 12 versioned asset links, tab roles and labels, Velthuis table,
`bd-search-help-button`, SVG clear button, `{% include 'welcome.html' %}` condition, Database Query tab, app.js `onerror`,
description and `og:type`, `og:site_name`, `og:title`, `og:description`.

Leave out: JSON-LD, canonical and `og:url`, both RSS links.
Keep: SBS text and links, the `title` on the email and language icons. The email link also gets upstream's `target`, `rel` and
`aria-label`.
The prepaint script and `id="settings-pane"` must both be present, or Settings stays collapsed on phones.

Verify: `grep -c '?v={{ webapp_asset_version }}' exporter/webapp/sbs_templates/home.html` (expect 12);
`grep -c 'rss.xml\|ld+json\|canonical' exporter/webapp/sbs_templates/home.html` (expect 0).

Structural refactor: none found beyond the listed parts.

- [x] **12. `sync-pro`** `exporter/webapp/ru_templates/home.html`

Same upstream parts, exclusions and checks as item 11 (expect 15 conflicts, because the text is translated). Finish item 11
first and use it as the structure to follow. Keep all existing Russian text and links, including the current «отчистить».

New Russian text, approved:

| English | Russian |
|---|---|
| Database Query (tab and title) | Запрос к базе данных |
| Find DPD headwords by what their fields contain | Поиск статей DPD по их содержимому |
| + filter / show / columns | + фильтр / показать / поля |
| type to find a field / default fields | введите название поля / поля по умолчанию |
| limit / fetch all fields | лимит / загружать все поля |
| tooltip "Off: ... On: ..." | Выкл.: каждый поиск загружает только показанные поля — это быстрее. Вкл.: каждый поиск загружает все поля, и для смены показанных полей новый поиск не нужен. |
| search / clear (query tab) | поиск / очистить |
| presets / choose a preset / preset name | шаблоны / выберите шаблон / название шаблона |
| save / delete | сохранить / удалить |
| export TSV / export JSON | экспорт TSV / экспорт JSON |
| and / or | и / или |
| field / value | поле / значение |
| contains / starts with / ends with / regex | содержит / начинается с / заканчивается на / regex |
| footer | Поиск ведётся по базе данных DPD, доступной по лицензии CC BY-NC-SA 4.0. (keep upstream's link on the licence name) |

`aria-label` text: search = поиск; Email updates = Подписаться на обновления; Clear history = Очистить историю;
smaller font size = уменьшить шрифт; larger font size = увеличить шрифт; join with the filter above = связь с фильтром выше;
search type = тип поиска; find a field = найти поле; remove filter = удалить фильтр. Each setting switch uses the Russian text
already next to it. Only the visible text is translated: `value="contains"`, `value="and"` and the other `value`, `id` and
`class` attributes stay in English, because db_query.js reads them.

Verify: the two greps from item 11, on this file.

Structural refactor: none found beyond the listed parts.

- [x] **13. `sync-pro`** Render check

Run `uv run python temp/sync_webapp/render_check.py`. Expect `all render checks passed`.
It covers, for `/` and `/sbs`: element ids against upstream's home page, asset versions and caching, description, welcome text,
deep links and query fields. It also covers lazy panels put back equal to the full result, ePitaka and SC Now on a headword page,
variant folding and plurals, `/gd`, `/dq_search`, `/robots.txt`, and that `/llms.txt` is absent.

Run once while planning, before the pull: it ran to the end and reported 35 failures, all for features not ported yet. Its
passing side has not been seen, so if a check fails after porting, check the script as well as the port.

- [x] **14. `sync-pro`** Final checks, then delete `temp/sync_webapp/`

Groups A to C are independent and can run in parallel. Run C with the variable exactly as shown.

A, static:
````bash
uv run ruff check exporter/webapp/main_ru.py exporter/webapp/toolkit_ru.py exporter/webapp/data_classes.py exporter/webapp/data_classes_ru.py tests/test_shadow_parity.py
uv run ruff format --check exporter/webapp/main_ru.py exporter/webapp/toolkit_ru.py exporter/webapp/data_classes.py exporter/webapp/data_classes_ru.py tests/test_shadow_parity.py
uv run pyright exporter/webapp/main_ru.py exporter/webapp/toolkit_ru.py exporter/webapp/data_classes.py exporter/webapp/data_classes_ru.py
uv run --with pyrefly pyrefly check --min-severity warn exporter/webapp/main_ru.py exporter/webapp/toolkit_ru.py exporter/webapp/data_classes.py exporter/webapp/data_classes_ru.py
````
The pyrefly `psutil` type-stub warning in main_ru.py is old and shared with upstream.

B, no database:
````bash
uv run pytest tests/test_shadow_parity.py tests/test_namespace_isolation.py tests/test_template_syntax.py tests/test_dead_templates.py -v
uv run pytest tests/exporter/webapp/test_startup_template.py tests/exporter/webapp/test_asset_version.py tests/exporter/webapp/test_summary_templates.py tests/exporter/webapp/test_deep_link_pending.py tests/exporter/webapp/test_dpd_headword.py -v
````
`test_shadow_copy_parity[...sutta_central_exporter_ru.py...]` already fails before the pull; it is not a webapp failure.

C, live database with writes blocked:
````bash
DPD_GUI2_ROLE=contributor-server uv run pytest tests/test_dps_webapp_observability.py -v
DPD_GUI2_ROLE=contributor-server uv run pytest tests/exporter/webapp/test_lazy_panels.py tests/exporter/webapp/test_db_query.py tests/exporter/webapp/test_site_files.py -v
````
Do not count the "ca" route tests in `test_variant_webapp.py` as webapp failures: `lookup.variant` has 0 rows in the live database until
`db/variants/main.py` runs. `render_check.py` tests folding with made-up rows instead.

Run while planning: group A on the current files, the four fork tests in B, and the first test in C. The upstream tests were not
run, because they arrive with the pull.

## Registry text for the orchestrator (same change as the edits)

`home.js` is already removed.
- `exporter/webapp/static/app.js` `local_changes`: "`performSearch` requests `/sbs/search_json` when the page language is `en`,
  otherwise `/search_json`." and "`render` start message has `en` and `ru` branches with local links (study-tools, dpd.rus)."
- Same entry, `watch_for`: "Keep start messages in step with `ru_templates/welcome.html` and `sbs_templates/welcome.html`." and
  "Upstream `test_startup_template.py` needs the literal `DPD_DESCRIPTION` line."
- `exporter/webapp/main_ru.py` `local_changes`: "`SITE_FACTS_RU` supplies the RU description; SBS uses upstream `SITE_FACTS`." and
  "`/llms.txt`, JSON-LD, canonical and `og:url` are not ported: they describe dpdict.net."
- `exporter/webapp/ru_templates/` `local_changes`: "`variant.html` has a copy of the `ru_plural` macro from `dpd_headword.html`."

## Stage 4, by hand

RU and SBS, desktop and phone width: History and Settings open and close; `/?q=dhamma` and `/sbs?q=dhamma`; several panels; ṃ/ṁ
switch; audio; Database Query search, preset and export. The query tab's own messages are in English on the RU page, as decided.

## Execution record, items 9-14

- app.js: 2 conflicts as planned. Both start messages have the `DPD_DESCRIPTION` line.
- main_ru.py: as planned. Deviation in layout only: upstream's three `globals.update` calls are one `template_globals` dict,
  applied to both template sets, so the values are not written twice.
- SBS home: 3 conflicts (email link and RSS, DPD tab opening tag, settings pane opening tag).
- RU home: merged against the finished SBS page, so 14 conflicts instead of 15. All took the new structure with Russian text.
- `render_check.py`: all render checks passed.
- Group A: clean, except the old `psutil` stub warning.
- Group B: 245 passed, 1 skipped, 1 failed (`sutta_central_exporter_ru.py` parity, exporters area). Upstream template tests, plus
  test_font_fallbacks, test_site_facts and test_precompressed_index: 84 passed.
- Group C: test_dps_webapp_observability 3 passed. The other three files passed. test_variant_webapp was run too: its 4 "ca" route
  tests fail because `lookup.variant` is empty in the live database; the rest pass.
- Extra: headless Chrome on RU and SBS at 1280 and 390 px, no script errors.
- Registry text above is still correct.
