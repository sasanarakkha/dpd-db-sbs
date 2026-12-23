# gui2 findings (range ee38f7a84..8dd95f5c0)

Read-only analysis. Nothing was launched and no gui2 test was run.

## 1. Webapp launcher (blocker `tools/fast_api_utils.py`)

- Deleted upstream in `6cfeac4dd`, together with `tests/tools/test_fast_api_utils.py`. **Nothing replaced it.**
  `gui2/preview.py` already renders the word into a static page, so upstream gui2 no longer starts a
  webapp. `gui2/server_lifecycle.py` is unrelated: idle sleep and update banners for the contributor server.
- Importers of the deleted module here: only `archive/gui`, `archive/dps/gui` (upstream leaves its own
  archive imports broken too) and the test that is deleted with it. `tools/fast_api_utils_dps.py` does
  not import it.
- Live users of `fast_api_utils_dps`: `gui2/main.py:23,802` (start) and `gui2/dps_view.py:19,500`
  (opens `/sbs/` after Update DB).
- **Smallest port:** leave `fast_api_utils_dps.py` and `dps_view.py` untouched. In `main()`, keep the
  import and call `start_dpd_server()` after `App(page)`, where it is now. Do not move it to `run_app()`:
  `tests/test_dps_exporters_functional.py:256` patches `gui2.main.start_dpd_server`.

## 2. `gui2/main.py`, 3-way

A trial `git merge-file` gives 8 conflicts. Recommended method: start from the upstream file and
re-apply the kept deltas below.

| Local delta | Action | Upstream overlap |
|---|---|---|
| `fast_api_utils_dps` import and `start_dpd_server()` call | keep | Upstream removed import and call. Conflict |
| Font scaler block and `DpdTextField` import | keep, after imports, before `TAB_LABELS` | Import block rewritten; `TYPE_CHECKING` block added at the same place. Conflict |
| `"DPS"` in `TAB_LABELS`, index 17 | keep | New `TAB_TOOLTIPS` right after it |
| DPS after Pass2Add in `tab_selection()` | keep | none |
| 17 in `_WARMUP_TAB_ORDER` | keep | none |
| Light/dark theme (3 lines) | keep | Theme lines unchanged upstream |
| Lazy `DpsView` import in `__init__`, lambda builder 17 | rewrite as `_make_dps()` and `17: self._make_dps` | All lambdas became `_make_*` methods with the import inside. Conflict |
| Typing edits: `cast`, `getattr(view, ...)`, `ft.Event[...]`, `_close_shortcuts_dialog`, `profiler = None` | **drop**, take upstream | Partly conflicting; not in the registry; no hook type-checks gui2. **Correction:** they keep the file at 0 pyright errors, upstream's has 24; see the open question in area_plans/gui2.md |

New requirements that a plain merge would miss:
1. **`TAB_TOOLTIPS` needs a `"DPS"` key.** `tab_tooltip()` does `TAB_TOOLTIPS[label]`, so without it
   `build_ui()` raises `KeyError` and the GUI does not open. Suggested text: "Edit the Russian and SBS
   data of a word."
2. **Tests would start real servers.** Upstream's `tests/gui2/test_main.py` has 14 `main(...)` call lines
   and no longer patches `start_dpd_server`. With our call kept, each would spawn `uvicorn --reload` on
   8080. Add an autouse fixture there that patches `gui2.main.start_dpd_server`.
3. Re-apply in the same test file: `"DPS"` in `TAB_LABELS`, and the DPS-after-Pass2Add expectation.

Cosmetic effect: `sandhi_view` is now imported after the font patch, so its module-level label style
(size 10) will be scaled to 14, as in the other tabs.

## 3. Contributor-server features on this laptop: inactive

- `server_lifecycle.attach` and its logs need `page.web and is_headless_server()`. The latter needs role
  `contributor-server` from `DPD_GUI2_ROLE` or `config.ini [gui2] role`; neither is set here.
- The watcher thread, and with it notice reading, idle sleep and `os._exit`, starts only from `attach`.
- `release_memory` on takeover is headless only. Scrolling canvas and disabled Alt keys are `page.web` only.
- **Not server-gated:** `_make_filter_tab` tests `is_not_primary()`, meaning username is not "1". This
  laptop has `username = deva`, and there is no `filter_presets_deva.json`. The DB tab will therefore open
  with one `lemma_1` filter and columns id, pos, grammar, meaning_1, meaning_2, meaning_lit, instead of
  root_key/family_root. Saving any preset overrides this.

## 4. DPS counterparts

Structural refactor check: none found that DPS files must copy. The lambda-to-method change is in
`main.py` only. Unchanged in range: toolkit, history, mixins, dpd_fields_classes, dpd_fields_functions,
dpd_fields_meaning, example_stash_manager, test_manager. No signature that DPS files call has changed.

| Upstream file | Change | DPS effect |
|---|---|---|
| dpd_fields.py | clears a stale "already in db" message | none; DPS adds no lemmas |
| dpd_fields_examples.py | label `KVA` to `KVa` | inherited by `dps_example_field` through `book_codes` |
| dpd_fields_lists.py | `family_compound` leaves `PASS1_FIELDS` | none |
| pass2_add_view.py | clipboard refusal handled, pass1 filter stays, contributor name shown | none; the DPS copy runs as its own task after the commit |
| preview.py | inflection table, embedded audio, owner per page | none; DPS does not import it |
| database_manager.py | `release_memory`, `note_new_lemma`, stale mark | none; additive |
| ui_utils.py | banners are not popups | none |
| books.py | `ap`, `ja`, `nidd1&2` split; new books | no DPS or RU/SBS user |
| paths.py | adds `pass1_stash_json_path` | none; no copy into `paths_dps.py` (1 June ruling) |

No-op review candidates: dps_fields.py, dps_fields_lists.py, dps_example_field.py, dps_view.py.

`tools/cst_source/parsers/misc.py`: source codes `KVA` become `KVa`. No `sbs` source column holds a
KVA code. Four `dpd_headwords` do (66540, 89621, 90085, 90123); that is upstream-owned data.

## 5. gui2/data

- **`pass1_auto_dhpa.json`:** a blocker because it is in `unique_paths` and upstream re-added the path.
  The local blob `ecaf08f81` is byte-identical to upstream `e55f4d698` (2025-10-22). It has 9567 AI drafts
  and **no local work**. Upstream now has 256 new entries, all of whose keys exist locally. Safe to take
  upstream; the old version stays in git history. The pull overwrites it even while it is in
  `unique_paths`, because only `no_sync_files` and `modified_upstream_files` are excluded from checkout.
- **`pass1_auto_ap.json`:** identical to the merge base; delete. Replaced by `tha-ap` and `thi-ap`.
- **`checked_alice.csv`, `manual_corrections_alice.tsv`:** already untracked here; on disk they are empty
  and gitignored. Nothing to lose.
- **Real local edits against the merge base:** `corrections_deva.json` (1 entry) and `additions_deva.json`
  (trailing newline only). Both are in `no_sync_files`, so the pull skips them.
- Every other upstream-modified gui2 data file is unedited here. Added files do not exist here, apart
  from dhpa. Take upstream.
- **`daily_log_deva.json`, `example_stash_deva.json`, `history_deva.json`:** written by
  `Gui2Paths.for_user("deva")`, absent upstream. Register in `unique_paths`, which protects them from
  the deletion pass.

## 6. Classification

- **port:** gui2/main.py
- **preserve:** tools/fast_api_utils_dps.py, dps_view.py and all other dps_* files, `*_deva.json`
- **mirror, delete:** tools/fast_api_utils.py, its test, pass1_auto_ap.json
- **mirror, verbatim:** every other changed gui2 path, tools/contrib_notice.py,
  tools/cst_source/parsers/misc.py, and the gui2 tests. Of the modified code, tool and gui2 test files,
  only `gui2/main.py` and `tests/gui2/test_main.py` carry local edits.
- Flet stays at `flet[all]==1.0.1`; `pyproject.toml` does not change in range.

## 7. Registry changes before the pull

1. `unique_paths`: remove `gui2/data/pass1_auto_dhpa.json`; add the three `*_deva.json` files.
2. Move `tools/fast_api_utils_dps.py` from `inspired_by_upstream` to `unique_paths`. Its `upstream` and
   `shadow_of` file disappears, so `validate_registry.py` would fail after acceptance.
3. `gui2/main.py` entry: say upstream has no server launcher since `6cfeac4dd`; replace the "if upstream
   switches" watch item; add the port notes from the old entry (8080 GUI, 8081 standalone, 127.0.0.1);
   add the `_make_dps` builder, the `TAB_TOOLTIPS["DPS"]` key and the test fixture.

Items 1 and 2 should clear both blockers on a prep rerun.

## 8. Dependencies

- **webapp:** `main_ru:app` must keep `/sbs`. `gui2/preview.py` uses `HeadwordData`, the webapp
  templates and `dpd.js`.
- **infra:** `preview.py` needs the new `make_inflection_table` in
  `db/inflections/generate_inflection_tables.py`. `.gitignore` gains `gui2/data/pass1_stash*.json`.
