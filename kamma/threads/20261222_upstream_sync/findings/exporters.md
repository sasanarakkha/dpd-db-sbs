# Findings: exporters

Range `ee38f7a84..8dd95f5c0`. No fork edits exist in any area file, so every verbatim pull is safe
(`git diff ee38f7a84 HEAD` on the area paths is empty). `go_modules/` is unchanged.

## INCIDENT: this analysis wrote to the live dpd.db

A throwaway probe ran old and new `generate_root_matrix()` against `dpd.db` to compare output. I had not
read the end of the function: it calls `db_session.commit()`. The new version ran last.

- `dpd_roots.root_matrix`: 739 of 753 rows now hold the upstream HTML with `<strong>` (25,285 tags).
  Their `updated_at` is `2026-12-22 16:16:13`. The other 14 rows still have `updated_at` 2026-11-05 or older.
- With `<strong>` removed, the new HTML equals the output of our current code for all 753 roots. The values
  stored before the probe were not saved, so equality with those is likely, not proven.
- No other table or column was written by the probe. Nothing was reverted, to avoid a second unapproved write.
- Effect: a local export made before the pull shows bold words in the root matrix. After the pull,
  `family_root.py` writes the same HTML anyway.
- To undo: `uv run python db/families/family_root.py` on the pre-pull code (it also rebuilds the family
  root tables), or copy the column from a backup. `updated_at` would not return. Owner's choice.

## Classification

| Path | Class | Action |
|---|---|---|
| `exporter/goldendict/templates/dpd_headword.jinja` | port | Two rows into RU and SBS templates |
| `exporter/goldendict/javascript/variants.js` | skip (shadow) | Pull upstream file; no RU/SBS copy |
| `exporter/variants/variants_exporter.py`, `variants_header.html` | verbatim | No RU/SBS copy exists |
| `exporter/mobile/mobile_exporter.py` | verbatim | Callers fixed upstream |
| `exporter/wxt_extension/*` | verbatim | No local copy |
| `db/families/root_matrix.py` | verbatim | Shared with RU; no shadow |
| `db/inflections/generate_inflection_tables.py` | verbatim | No shadow |
| `db/inflections/templates/{ar fem,hiti fut}.tsv` | verbatim | Regenerate inflections after pull |
| `db/sanskrit/root_families_sanskrit.tsv` | verbatim | Data |
| `db/variants/extract_variants_from_sya.py` | verbatim | Fixes a footnote range bug; no local copy |
| `tests/db/*`, `tests/exporter/{goldendict,variants}/*` | verbatim | New upstream tests |

## Port: headword template (RU and SBS)

Shadows: `exporter/goldendict/ru_components/templates/dpd_headword_ru.jinja`,
`exporter/goldendict/sbs_templates/dpd_headword_sbs.jinja`.

1. ePitaka row (#300), `{% if d.su.epitaka_web_link %}`: after the `has_tpr` row, before `TipitakaPali.org`
   (RU line 217, SBS line 232, the `{% if d.su.cst_code %}` lines). Use `epitaka_web_link`, not
   `epitaka_link`: upstream's test notes that GoldenDict does not hand `epitaka://` links to the system.
2. SC Now row, `{% if d.su.sc_now_link %}`: between SC Express and SC Voice (RU line 461, SBS line 476).

No ids or classes are added, so no `ru_`/`sbs_` prefixing. SBS text is identical to upstream.

RU strings:

| Upstream | Proposed RU | Note |
|---|---|---|
| `ePitaka` (row label) | `ePitaka` | Name |
| `SC Now` (row label) | `SC Now` | Name; matches `SC Express`, `SC Voice` |
| `Open in ePitaka` (link) | `Открыть в ePitaka` | Rest of the RU sutta table is in English (`File`, `Links`, `English Translation`), so English is the alternative |

Both properties come from `db/models.py` (infra). If they are missing, the rows vanish with no error,
because jinja treats an undefined value as false.

## variants.js and folded variants (#99)

- Only `variants_exporter.py` ships it (`js_paths=[pth.variants_js_path]`) and only `variants_header.html`
  loads it. `main_ru.py` and `main_sbs.py` do not list it and need no change.
- RU/SBS GoldenDict has no table of variant readings. `export_variant_spelling_ru.py` is another
  feature (`dpd_variant_reading_ru.jinja`), and its upstream source is unchanged.
- `ru_release.yml` runs the English exporter and `ru_zip_goldendict_mdict.py` zips the whole `dpd-variants`
  folder, so RU users receive the folding with English button text (`show all N variants`, `show fewer`).
  That dictionary is already in English.
- The prep manifest target `ru_components/javascript/variants.js` is a mechanical guess: do not create it.
  `check_shadow_modifications.py` will report the RU javascript folder. Proposed ledger entry, with the sync
  commit SHA once known: source `exporter/goldendict/javascript/`, shadow
  `exporter/goldendict/ru_components/javascript/`, changed_paths `["exporter/goldendict/javascript/variants.js"]`,
  reason "Loaded only by the shared English variants exporter; RU has no variants exporter."
- CSS: `button.variants-more` (new), plus existing `.hidden` and `.dpd-link`.

## Dependencies

| Needed | Owner | If missing |
|---|---|---|
| `SuttaInfo.epitaka_web_link`, `sc_now_link` in `db/models.py` | infra | Rows silently absent |
| `VariantData(result, fold=False)`, `rows_shown`, `row_count`, `folded` in `exporter/webapp/data_classes.py` (registered as modified, so merged by hand) | webapp | `variants_exporter.py` fails with TypeError; RU release breaks |
| `variants_js_path` in `tools/paths.py` | infra | `variants_exporter.py` fails |
| `button.variants-more` in `identity/css/dpd-css-and-fonts.css` | webapp | Button looks like a default grey button |

`identity/css` is needed by GoldenDict only for that button. The new `.error` rules are not used here.

## mobile_exporter.py

Upstream removed `--cone` and the Cone and CPD exports. In the range only `--cone` existed here; there was no
`--peu` or `--wordnet` flag, and WordNet is still always exported. Local callers passing `--cone`:
`justfile:192` and `scripts/bash/makedict.py:19`. Both are unregistered and upstream drops the flag from both.
`draft_release.yml` and `mobile_release.yml` pass no flags. An old caller would stop with an argparse error.

## root_matrix.py

- Signature and return type are unchanged (`dict[str, str]`). Only caller: `db/families/family_root.py`.
  `family_root_ru.py` does not call it.
- Words with an English meaning (✔ or ◑) are wrapped in `<strong>`.
- RU GoldenDict and RU webapp run `ru_replace_abbreviations(r.root_matrix, "root")` on this HTML. Checked on
  all 753 roots: no `<strong>` tag is lost, and the text is otherwise the same as before.
- On RU pages bold therefore means "has an English meaning", not "has a Russian translation".
- No CSS needed: `strong` is bold by default; `table.root_matrix td b` keeps its accent colour.

## generate_inflection_tables.py

- Refactor: the table code moves from an `InflectionsManager` method to `make_inflection_table(i, template,
  tipitaka_words)`. No fork copy exists. The only fork-side importer, `gui2/global_tab_view.py`, uses
  `InflectionsManager()`, which keeps its interface. Upstream `gui2/preview.py` imports the new function (gui2).
- 2,026 sampled headwords (id divisible by 40), with `tipitaka_words=None`: output equals the stored
  `inflections_html` with grey spans removed. RU `ru_inflections_html` and the `"gray" in` checks still work.
- Template data changes affect 26 `ar fem` and 21 `hiti fut` headwords.

## Structural refactors for shadows

None found. No registered shadow or inspired copy has a Python source changed in this area.

## Checks run

Baseline before the pull, 291 passed: `test_template_structure.py`, `test_template_syntax.py`,
`test_dead_templates.py`, `exporter/goldendict/test_dpd_headword.py`, `exporter/variants/test_variants_exporter.py`.
`test_template_structure.py` only prints structural differences, so it does not prove the port. The plan needs a
render check of the RU and SBS templates with both links set and unset.

`lookup.variant` is empty in the live DB, so folding cannot be seen locally until `db/variants/main.py` runs.
