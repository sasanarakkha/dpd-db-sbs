# Findings: webapp

Range `ee38f7a84..8dd95f5c0`. Trial merges, DOM-id diffs and the lazy-panel probe were run on real files;
nothing was tested in a browser.

## 1. Main risk: what breaks if shared JS/CSS is pulled but the shadows are not ported

| Shared code expects | RU/SBS today | Effect if not ported |
|---|---|---|
| `window.DPD_DESCRIPTION` (app.js start message) | not set | welcome text shows the word "undefined" |
| `id="settings-pane"` (home.js, prepaint classes) | class only, no id | fallback works while there is no prepaint script. **If the prepaint script is ported without the id, `startup-settings-*` is never removed and Settings stays collapsed on phones.** Port both together |
| `window.dpdReadPreference` + prepaint script | missing | home.js has a fallback; layout jumps on load |
| storage keys `historyPaneVisible` / `settingsPaneVisible` | local home.js uses `history-panel-visible` / `settings-panel-visible` | prepaint and toggle disagree. See home.js below |
| `lazy=1&fold=1` on search | `/search_json`, `/sbs/search_json` ignore them | works, but without the speed gain or folding |
| `dq-*` ids, `/dq_search`, `dq_*` globals | missing | db_query.js exits quietly (`if (!form) return`); no tab |
| `?v={{ webapp_asset_version }}` | unversioned URLs | old cached JS can run with new JS after a deploy (app.js, bold_definitions.js and tipitaka_translations.js now call each other) |
| `id="bd-search-help-button"` | duplicate `search-help-button` | help box cut off on phones |
| `role="tab"` / `tablist` | missing | no error; keyboard and screen-reader support missing |

All other ids and classes the new JS looks up exist in both shadows. `.variants-more` and `openPanels` are
guarded. Nothing crashes.

**Lazy panels probe** (upstream splitter on rendered RU and SBS results for dhamma, kata, ca, gacchati,
eka, buddha, mettā, sn1.1, an8.1, √kar, evaṃ, dn1): every hidden panel split, no duplicate ids, no
fallback. dhamma RU 1,734,887 -> 47,764 characters; SBS 2,259,420 -> 56,833. SBS `sbs_example_*` panels
use the same `hidden` + id form.

## 2. Classification

### Verbatim pull (unregistered)
README.md, main.py, toolkit.py, precompressed_index.py, db_query.py, lazy_panels.py, site_facts.py,
templates/*, static/{bold_definitions,db_query,dpd,tipitaka_translations}.js,
static/{db_query,dpd,home,tt}.css, identity/css/*. The local versions of the existing py/js/css files
and of `templates/` and `identity/css/` equal the `from` SHA, so nothing local is lost.

### static/home.js: becomes verbatim, remove from registry
Upstream deleted its start message; welcome.html and app.js now render it, so the registered RU/SBS block
has no purpose. **Trap: a 3-way merge has 0 conflicts but gives a wrong result.** It keeps the old start
message and adds the old-key `initPanelToggle` calls outside DOMContentLoaded. Take upstream's file whole.
Side effect: a saved "hide History/Settings pane" choice resets once.

### static/app.js: port (3-way, 2 conflicts)
1. Fetch line: `${searchUrl}?q=${encodeURIComponent(appState.dpd.searchTerm)}&lazy=1&fold=1`.
2. Start message: keep the en/ru branches and local links; add
   `<p class="message">${window.DPD_DESCRIPTION}</p>` as first line of both. Keep that literal text:
   upstream `test_startup_template.py` looks for it.
The new error text already has an upstream Russian branch: «Ошибка при получении ответа.»

### data_classes.py: port (0 conflicts); data_classes_ru.py: mirror
Copy `VariantData` (`rows_shown`, `fold`, `row_count`, `folded`).

### toolkit_ru.py: mirror
`fold_variants: bool = False` parameter, passed to `VariantData(..., fold=fold_variants)`.

### main_ru.py: port by feature

| Upstream change in main.py | Class | RU/SBS action |
|---|---|---|
| lazy panels (#282) | port | `lazy` and `fold` on both `/search_json` routes; split when lazy |
| variant folding (#99) | port | `fold_variants=True` on `/sbs/search_html`, `/gd`, `/sbs/gd`; `=fold` on JSON routes |
| asset version (#281, #285) | port | `static_files` variable, digest, globals on both template sets, `static_files.asset_version`. **Must run after `update_webapp_css()`; the globals block is before it now, so move it** |
| database query (#199) | port | `/dq_search` and `dq_globals` on both template sets; one shared endpoint |
| site facts (#303): description | port | `site` global: upstream `SITE_FACTS` for SBS, small RU dict for RU |
| `/robots.txt` | port | same function |
| `/llms.txt`, JSON-LD, canonical and og:url | skip | they state facts about dpdict.net, wrong for ru.dpdict.net |

`/dq_search` is not in `LOOKUP_PATHS` upstream either.

### home.html (RU 15 conflicts, SBS 3): port into both

| Part | Class |
|---|---|
| prepaint script, `settings-pane` id, `search-pending` class, app.js `onerror` | port together |
| `?v=` on 5 css + 7 js, db_query.css and db_query.js tags | port |
| tab roles, aria labels, `for=` labels, `aria-live` | port, Russian labels |
| Velthuis table, `bd-search-help-button`, SVG clear button | port |
| `{% include 'welcome.html' %}` | port; new welcome.html in both folders, same text and links as the app.js branches |
| Database Query tab | port |
| description, og:type/site_name/title/description | port |
| JSON-LD, canonical, og:url, RSS link | skip (RSS: 1 June ruling) |
| email link `target="dpd_email_updates" rel="noopener"` + aria-label | port; keep local `title` |

### Other templates, both folders
- `*_summary.html`, 12 per folder: arrow link gets `aria-hidden="true" tabindex="-1"`. RU has
  `rpd_summary.html` in place of `epd_summary.html`; the manifest wrongly maps the RU target to epd_summary.
- `variant.html`: port folding (trial merge clean in both).
- `dpd_headword.html`:
  - SBS: ePitaka row after TPR, SC Now row between SC Express and SC Voice, delete the unused second
    `sets_` block (line 1650).
  - RU: ePitaka row after TPR; SC Now as a line in the combined links cell after SC Express. RU never had
    the `sets_` block.

### Structural refactors
None found beyond the items above (new `fold_variants` signature, moved globals block).

## 3. Russian strings to approve

| English | Proposed Russian |
|---|---|
| description | Электронный словарь пали (DPD) — бесплатный словарь языка пали с русским переводом: корни, разбор составных слов, словоформы и примеры из Палийского канона. |
| Database Query (tab, title) | Запрос к базе данных |
| Find DPD headwords by what their fields contain | Поиск заглавных слов DPD по содержимому их полей |
| + filter / show / columns | + фильтр / показать / поля |
| type to find a field / default fields | введите название поля / поля по умолчанию |
| limit / fetch all fields | лимит / загружать все поля |
| Off: ... On: ... (tooltip) | Выкл.: каждый поиск загружает только показанные поля — это быстрее. Вкл.: каждый поиск загружает все поля, и для смены показанных полей новый поиск не нужен. |
| search / clear | поиск / очистить |
| presets / choose a preset / preset name | шаблоны / выберите шаблон / название шаблона |
| save / delete | сохранить / удалить |
| export TSV / export JSON | экспорт TSV / экспорт JSON |
| and / or | и / или |
| field / value | поле / значение |
| contains / starts with / ends with / regex | содержит / начинается с / заканчивается на / regex |
| footer | Поиск ведётся по базе данных DPD, доступной по лицензии CC BY-NC-SA 4.0. |
| Open in ePitaka | Открыть в ePitaka |
| SC Now (link text) | SC Now |
| show all N variants (three forms; N is 20 or more) | показать все 21 отличную форму / все 22 отличные формы / все 25 отличных форм |
| show fewer | свернуть |

Screen-reader only: search = поиск; Email updates = Подписаться на обновления; Clear history = Очистить историю;
smaller / larger font size = уменьшить / увеличить шрифт; join with the filter above = связь с фильтром выше;
search type = тип поиска; find a field = найти поле; remove filter = удалить фильтр. Setting switches reuse
their visible Russian text.

The plural needs the `ru_plural` macro copied into variant.html. It cannot be imported from
dpd_headword.html, because importing runs that template without `d`.

## 4. Decisions

### DISCUSS
1. **Language of messages made by db_query.js.** The file has about 10 fixed English messages ("8 fields",
   "Showing the first 100 results...", "Search again to show ...").
   - A (recommended): pull verbatim; the RU form is Russian, these messages stay English. The RU
     Translations tab already works this way ("Found 100+ results"), and field names are English anyway.
   - B: register db_query.js as a modified file and add Russian branches, as in app.js. One more merge
     each sync.
   Either way the tab searches only `DpdHeadword` columns. `ru_meaning` and SBS fields are in other tables,
   so RU users cannot search Russian meanings here. Adding that is new logic, for its own thread.
2. **Russian wording** in section 3.

### DECIDED
- Port lazy panels, folding, asset version, Database Query, accessibility, ePitaka and SC Now to RU and SBS
  (November D11: owner took all optional webapp features).
- Skip llms.txt, JSON-LD, canonical and og:url (English-only extras, 1 June).
- home.js: upstream verbatim.
- Link in RU variant.html goes to `https://devamitta.github.io/dpd.rus/features/variants/`
  (November Q1; the RU page exists). The line is old, but this file is edited anyway.

## 5. Registry changes

Before the pull:
- Remove `exporter/webapp/static/home.js` from `modified_upstream_files`.

With the edits:
- app.js `local_changes`: en/ru start messages, `searchUrl` switch to `/sbs/search_json`. `watch_for`: the
  `DPD_DESCRIPTION` line is checked by an upstream test. Drop the note about keeping links in sync with home.js;
  sync with `welcome.html` instead.
- main_ru.py: `/llms.txt` and JSON-LD not ported; RU description dict.
- The five `needs_classification` webapp files are upstream-only and need no entry (db_query.js only if B).

`tests/test_shadow_parity.py`, main_ru.py whitelist: imports `exporter.webapp.site_facts.JSON_LD`,
`exporter.webapp.site_facts.LLMS_TXT`; function `llms_txt`.

## 6. Dependencies on other areas
- infra, `db/models.py`: `epitaka_link` and `sc_now_link` are used by the webapp templates. `epitaka_web_link` is
  used by GoldenDict only; `epitaka_code` only inside models.py. If missing, Jinja hides the rows silently.
- infra, `tools/search_deadline.py`: compile cache 4 -> 16, needed for Database Query speed.
- infra, `tools/css_manager.py`: writes the new header into static/dpd.css; pull with it or the file changes at
  every start.
- infra, tests: upstream tests under `tests/exporter/webapp/` test main.py and `templates/`, not the shadows.
- exporters: `identity/css` adds `button.variants-more` and `.error`; variant folding there is separate.
- docs: `docs/webapp/database_query.md` has no RU page yet; it is in the translation queue.

## 7. Existing problems, not part of this sync
- app.js `searchURL()` always builds `/?tab=...`, so after a search on `/sbs` the address becomes the RU
  page, and a reload shows Russian. Same as before this range.
- «отчистить» in the RU home page should be «очистить».
- RU deconstructor.html and grammar.html still link to the English docs. In dpd_headword.html line 1477 the
  English link names the source dictionary and looks intentional.
- RU dpd_headword.html buttons, except feedback, have no `href="#"`, so the Tab key cannot reach them.
- SBS dpd_headword.html uses `d.rus_complete`, which data_classes.py does not set, so it is empty.
- main.py with the local app.js would call `/sbs/search_json`, which main.py does not have. Only main_ru.py
  works with the local app.js.

## 8. Check by hand in Stage 4
Phone width: Settings and History open and close, `/?q=dhamma` and `/sbs?q=dhamma`. Desktop: open several
panels, ṃ/ṁ switch, audio, "ca" variants button, Database Query search, preset and export, on RU and SBS.
