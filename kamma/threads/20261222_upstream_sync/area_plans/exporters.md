# Area plan: exporters

Findings: `../findings/exporters.md`. Runs after the pull, after infra (`db/models.py`, `tools/paths.py`) and
after webapp (`exporter/webapp/data_classes.py`).

User decisions: RU link text is `Открыть в ePitaka`; `ePitaka` and `SC Now` stay as names; the new
`root_matrix` values in `dpd.db` stay as they are.

**Database rule for every item:** never write to `dpd.db` and never run a generator or exporter directly.
Only SC3 opens the database, read-only (`mode=ro`), with its output sent to a temporary folder.

**Structural refactor check:** none found. The template diff only adds two rows, and no Python source with an
RU/SBS shadow changed in this area. **Union types:** none changed.

Line numbers are left out because the four edits move them. F1-F4 are independent; one agent does all four.

## Before the edits

### [x] P1. Dependencies are in place (`sync-pro`)

Run in parallel. If any fails, stop and report; do not fix another area's file.

- `grep -nE 'def (epitaka_web_link|sc_now_link)' db/models.py` prints 2 lines.
- `grep -n 'variants_js_path' tools/paths.py` prints 1 line.
- `grep -nE 'fold: bool = False|rows_shown = |self.folded = ' exporter/webapp/data_classes.py` prints 3 lines.
- `grep -c 'button.variants-more' identity/css/dpd-css-and-fonts.css` prints `1`.
- `grep -n -e '--cone' justfile scripts/bash/makedict.py exporter/mobile/mobile_exporter.py` prints nothing.

## Edits

### [x] F1. RU: ePitaka row (`sync-fast`)

File: `exporter/goldendict/ru_components/templates/dpd_headword_ru.jinja`

Insert the new code directly before this anchor. The anchor occurs once; keep it unchanged.

Anchor:
```jinja
        {% if d.su.cst_code %}
        <tr>
            <th>
                TipitakaPali.org
```

New code (it ends with one blank line):
```jinja
        {% if d.su.epitaka_web_link %}
        <tr>
            <th>
                ePitaka
            </th>
            <td>
                <a href="{{ d.su.epitaka_web_link }}" target="_blank">Открыть в ePitaka</a>
            </td>
        </tr>
        {% endif %}

```

Verify: `grep -c 'd.su.epitaka_web_link' exporter/goldendict/ru_components/templates/dpd_headword_ru.jinja` prints `2`.

### [x] F2. RU: SC Now row (`sync-fast`)

File: `exporter/goldendict/ru_components/templates/dpd_headword_ru.jinja`

Insert the new code directly before this anchor. The anchor occurs once; keep it unchanged.

Anchor:
```jinja
        {% if d.su.sc_voice_link %}
```

New code (it ends with one blank line):
```jinja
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

```

Verify: `grep -c 'd.su.sc_now_link' exporter/goldendict/ru_components/templates/dpd_headword_ru.jinja` prints `3`.

### [x] F3. SBS: ePitaka row (`sync-fast`)

File: `exporter/goldendict/sbs_templates/dpd_headword_sbs.jinja`

Insert the new code directly before this anchor. The anchor occurs once; keep it unchanged.

Anchor:
```jinja
        {% if d.su.cst_code %}
        <tr>
            <th>
                TipitakaPali.org
```

New code (it ends with one blank line):
```jinja
        {% if d.su.epitaka_web_link %}
        <tr>
            <th>
                ePitaka
            </th>
            <td>
                <a href="{{ d.su.epitaka_web_link }}" target="_blank">Open in ePitaka</a>
            </td>
        </tr>
        {% endif %}

```

Verify: `grep -c 'd.su.epitaka_web_link' exporter/goldendict/sbs_templates/dpd_headword_sbs.jinja` prints `2`.

### [x] F4. SBS: SC Now row (`sync-fast`)

File: `exporter/goldendict/sbs_templates/dpd_headword_sbs.jinja`

Insert the new code directly before this anchor. The anchor occurs once; keep it unchanged.

Anchor:
```jinja
        {% if d.su.sc_voice_link %}
```

New code (it ends with one blank line):
```jinja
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

```

Verify: `grep -c 'd.su.sc_now_link' exporter/goldendict/sbs_templates/dpd_headword_sbs.jinja` prints `3`.

## After the edits

### [x] V1. Render check (`sync-pro`)

`uv run python kamma/threads/20261222_upstream_sync/artifacts/render_sutta_rows.py`

Exit code 0 and 14 `ok` lines. It renders both templates with hand-made `SuttaInfo` objects and proves:
- sutta AN4.126: both rows appear once, with the right link, text and place, and there is no `epitaka://` link;
- saṃyutta page SN1: SC links appear, but no ePitaka row;
- a word without sutta info: neither row.

### [x] V2. Tests (`sync-pro`)

Run in parallel:
- `uv run pytest tests/test_template_structure.py tests/test_template_syntax.py tests/test_dead_templates.py -q`
- `uv run pytest tests/exporter/goldendict/test_dpd_headword.py tests/exporter/variants -q`
- `uv run pytest tests/db/test_sutta_info.py tests/db/test_sutta_info_epitaka_link.py tests/db/variants/test_extract_variants_from_sya.py -q`
  Known failure, present before the pull: `test_sutta_info_tbw_range_code_has_no_hyphen_in_book_folder`. The test
  expects upstream's fixed `https://thebuddhaswords.net/`; the fork's `SuttaInfo.tbw` in `db/models.py` reads
  `[dictionary] link_url` from `config.ini`, which is set to `buddhas-words.sbs.rocks` on this machine. Any other
  failure is new. This belongs to infra (`findings/infra.md`, `tbw` note); do not change it here.

### [x] V3. No stray files (`sync-pro`)

`ls exporter/goldendict/ru_components/javascript/variants.js` must fail: that file is not created (see findings).

## Addition: two sync tests that fail before the pull (approved by the user)

`guide.md` § Sync Scope requires these fixes. Run after the pull, infra and webapp. The webapp plan's item 4 edits
the `main_ru.py` entry of the same WHITELIST; no anchor below touches that entry, so the order does not matter.
Use one editor at a time on that file.

### [x] SC1. Port upstream's structure into the RU Sutta Central exporter (`sync-pro`)

File: `exporter/sutta_central/sutta_central_exporter_ru.py`. Mirror `exporter/sutta_central/sutta_central_exporter.py`
(upstream commits e5612b656, 30a2a7bc0, bbfce5364; the file does not change in this range).

Port:
- `ClassVar[list[str]]` on `sc_books_list`; `Session` from `sqlalchemy.orm`; drop the coding line and `rich.print`.
- Create `pth`, `ru_pth`, `db_session` and the empty dicts and lists in `__init__`, so importing the module no longer
  opens `dpd.db`. Remove the class-level versions, `lookup_db` and `headword_db`.
- Remove the unused `make_sc_books_list()` and its `sc_texts` import.
- `make_lookup_dict()`: query only the SC text words, in chunks of 900.
- `make_headwords_dict()`: no sorting; the dict is only read by id.
- `make_sc_dict()`: `headword_id` instead of `id`; take `deconstructions[0]`.
- `flip()`: plain `replace`. Debug printing through `pr.white`. `Path.open`. Return types on every method and `main()`.

Keep:
- Registered: `RuPaths` and the output path, `ru_meaning` before `ru_meaning_raw`, `ru_replace_abbreviations`, and the
  `--with-ai` / `--with-eng-fallback` options.
- Not listed in the registry, but part of the RU version: class name `SuttaCentralExporterRu`; the `make_sc_ru` config
  gate (upstream's gate change in 30a2a7bc0 concerns only the English file); `None` for untranslated headwords;
  `make_meaning_combo` for the English fallback (upstream used `meaning_combo_html` before these commits too, so it is
  not a missed change); and the `mkdir` before saving.

**Output:** byte-identical, see SC3. Structural refactor: this item is the refactor. Union types: none.

Verify in parallel: `uv run ruff check <file>`, `uv run ruff format --check <file>`, `uv run pyright <file>`,
`uv run --with pyrefly pyrefly check --min-severity warn <file>`, with the literal path above for `<file>`.

### [x] SC2. Update the tests that depend on the old structure (`sync-pro`)

File: `tests/test_sutta_central_exporter_ru.py`. In a trial port, 47 of 61 tests passed unchanged, including every test of
entry text, `flip`, matching and compiling. Do not edit those. Change only these, keeping what each one proves:

- `TestMakeLookupDict` (4 tests): rows now come from `query().filter().all()`, and `sc_word_set` must be set, or no query runs.
  `test_empty_db_gives_empty_dict` still passes without that, but would prove nothing. Add one test that a set of more
  than 900 words is queried in more than one chunk and that no word is lost.
- `TestMakeHeadwordsDict::test_headword_db_sorted_by_lemma`: delete; `headword_db` is gone.
- `TestSaveScDict`: write to a real file under `tmp_path` instead of patching `builtins.open`. Keep the `mkdir`, content,
  Unicode, empty list and path checks.
- `patched_init` fixture: also patch `get_db_session` in the module, so no test opens `dpd.db`.
- Module docstring: remove the statement that the class opens a session when it is defined.

Verify: `uv run pytest tests/test_sutta_central_exporter_ru.py -v`

### [x] SC3. Prove the output is unchanged (`sync-pro`)

`uv run python kamma/threads/20261222_upstream_sync/artifacts/compare_sc_ru_output.py`

Exit code 0 and three `identical` lines: default options, `--with-ai`, and both options. It runs the exporter from
`HEAD` and the working-tree exporter in one process, with the same texts and data. It opens `dpd.db` with `mode=ro`
and writes only to a temporary folder. It takes about 1 minute and 7 GB of memory, so run it alone. If a line says
`DIFFERENT`, stop and report.

The pull changes `tools/cst_sc_text_sets.py`. Both exporters use the same version of it here, so this check covers the port
only, not a change in the word list compared with the last release.

### [x] W1. kindle: drop three dead functions (`sync-fast`)

File: `tests/test_shadow_parity.py`. The old text occurs once.

Replace:
```python
            "html_friendly",
            "make_mobi",
            "parse_args",
            "render_deconstructor_entry",
            "render_dpd_xhtml",
```

with:
```python
            "make_mobi",
            "render_dpd_xhtml",
```

Verify: `uv run ruff check tests/test_shadow_parity.py`

### [x] W2. kindle: drop two dead imports (`sync-fast`)

File: `tests/test_shadow_parity.py`. The old text occurs once.

Replace:
```python
            "zip_epub",
        ],
        "imports": [
            "argparse",
            "pathlib.Path",
        ],
    },
```

with:
```python
            "zip_epub",
        ],
    },
```

Verify: `uv run ruff check tests/test_shadow_parity.py`

### [x] W3. Sutta Central: whitelist the RU class name (`sync-fast`)

File: `tests/test_shadow_parity.py`. The old text occurs once.

Replace:
```python
    "exporter/tbw/tbw_exporter_ru.py": {
```

with:
```python
    "exporter/sutta_central/sutta_central_exporter_ru.py": {
        # RU name: SuttaCentralExporterRu
        "classes": ["SuttaCentralExporter"],
    },
    "exporter/tbw/tbw_exporter_ru.py": {
```

Verify: `uv run ruff check tests/test_shadow_parity.py`

### [x] W4. dps_example_field: drop the old remove_bold_tags path (`sync-fast`)

File: `tests/test_shadow_parity.py`. The old text occurs once.

Replace:
```python
            "gui2.dpd_fields_functions.remove_bold_tags",
            "tools.clean_sentence.split_pali_sentence_into_words",
```

with:
```python
            "tools.clean_sentence.split_pali_sentence_into_words",
```

Verify: `uv run ruff check tests/test_shadow_parity.py`

### [x] W5. dps_example_field: drop two more old import paths (`sync-fast`)

File: `tests/test_shadow_parity.py`. The old text occurs once.

Replace:
```python
            "tools.cst_source.find_cst_source_sutta_example",
            "gui2.dpd_fields_functions.remove_brackets",
            "gui2.flet_functions.highlight_word_in_sentence",
```

with:
```python
            "gui2.flet_functions.highlight_word_in_sentence",
```

Verify: `uv run ruff check tests/test_shadow_parity.py`

### [x] W6. dps_meaning_field: drop two dead functions (`sync-fast`)

File: `tests/test_shadow_parity.py`. The old text occurs once.

Replace:
```python
            "_handle_on_focus",
            "_handle_on_blur",
            "helper_text",
```

with:
```python
            "helper_text",
```

Verify: `uv run ruff check tests/test_shadow_parity.py`

Why each entry goes (checked against `8dd95f5c0`):

| Entry | Upstream now |
|---|---|
| kindle `argparse`, `pathlib.Path`, `parse_args`, `render_deconstructor_entry` | Gone from `kindle_exporter.py` |
| kindle `html_friendly` | Defined in `exporter/kindle/data_classes.py`; `kindle_exporter.py` only imports it |
| example field: 3 old import paths | Moved to `tools.example_cleaning` and `tools.cst_source.extractor`; those paths are already in the list |
| meaning field `_handle_on_focus`, `_handle_on_blur` | Still there, but now `async def`, which the parity test does not collect |

W1-W6 have no structural refactor or union types.

### [x] W7. Both tests pass (`sync-pro`, after SC1 and W1-W6)

`uv run pytest tests/test_shadow_parity.py tests/test_whitelist_liveness.py -v`

## For the orchestrator

- [ ] After the sync commit, add this entry to `kamma/upstream_sync/reviewed_shadow_noops.json`, with the SHA of
  that commit in `sync_commit`:
```json
{
  "sync_commit": "<sync commit SHA>",
  "source": "exporter/goldendict/javascript/",
  "shadow": "exporter/goldendict/ru_components/javascript/",
  "changed_paths": ["exporter/goldendict/javascript/variants.js"],
  "reason": "variants.js is loaded only by the shared English variants exporter; RU has no variants exporter."
}
```
- No registry change is needed before the pull. Optional, with SC1: add to `local_changes` of `sutta_central_exporter_ru.py`
  the class name, the `make_sc_ru` gate and the plain-text English fallback, which are not listed there now.
- W7 also needs webapp to keep the fork's `config_test` import in `exporter/webapp/data_classes.py`. Upstream has no such
  import, so without it the `data_classes_ru.py` whitelist entry becomes dead.
- Stage 4, for the user: open a sutta in the RU and SBS dictionaries in GoldenDict and click both new links.
  Folded variants show only after the variants data and `dpd-variants` are rebuilt.
- Inflection template changes (`ar fem`, `hiti fut`) and bold matrix words reach the database at the next normal
  component build. This plan does not run it.

## Verify commands tried before the pull (2026-12-23)

- Render script on the current templates: exit 1, the 8 row checks fail as they should, the other 6 pass.
- Render script on temporary copies with the F1-F4 blocks taken from this file, and stand-ins for the two missing
  `SuttaInfo` properties: 14 of 14 pass. The `grep -c` counts in F1-F4 also match there.
- P1: fails now, as expected before the pull. The same patterns match the target commit `8dd95f5c0`.
- V2: 253 passed; 38 passed; 60 passed and the 1 known failure. `test_sutta_info_epitaka_link.py` arrives with the pull.
- V3: file absent, as required.
- SC1-SC3, tried with a temporary trial port (deleted): ruff, pyright and the parity check pass. SC3 gave three `identical`
  results (19.9, 38.2 and 38.4 MB) and `dpd.db` did not change. The old tests gave 47 passed and 14 failed; SC2 covers those 14.
- W1-W6, applied to a copy: ruff passes; the result is the same before or after webapp's item 4. Against the target commit,
  no dead or missing entry is left for the kindle, Sutta Central or `gui2/dps_*` shadows.
- W7: fails now with exactly the two known failures (35 passed).

## Execution results (2026-12-23, after the pull, infra and webapp)

- P1, F1-F4, V1, V3: done. V1 gave 14 `ok`, exit 0.
- V2: 259 passed; 49 passed; 75 passed and 1 failed, the known `test_sutta_info_tbw_range_code_has_no_hyphen_in_book_folder`.
- SC1, SC2: done. ruff, format, pyright and pyrefly are clean; 62 tests pass. The only remaining differences from the
  upstream exporter are the RU ones listed under "Keep".
- SC3: byte-identical in all three modes (sha256 `1c21b241e088`, `fc007093be14`, `2a626177d4e4`), the same hashes as the
  trial before the pull. `dpd.db` size and modification time did not change.
- W1-W6: done. W7: `test_shadow_parity.py` 32 passed, `test_whitelist_liveness.py` 5 passed.

Deviations:
- SC3 takes the old exporter from `HEAD`, as the orchestrator asked. After the sync commit, `HEAD` holds the new exporter,
  so the script then compares it with itself. To repeat the check later, set `OLD_COMMIT` to `a60d0c182`.
- SC2 adds one test beyond the plan: saving works when the folder already exists.
