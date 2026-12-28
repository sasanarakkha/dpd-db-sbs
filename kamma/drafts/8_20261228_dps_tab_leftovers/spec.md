# Spec: Leftovers from the DPS tab thread (#61)

- **Status:** draft, not approved. Nothing below is implemented.
- **Issue:** none yet.
- **Origin:** `plan.md` (Leftovers) and `review.md` of `20261227_dps_tab_data`, 2026-12-28.
- **To start:** move this folder to `kamma/threads/` after approval and write `plan.md`.

## 1. "Reload" and "Last" keep old values beside a new sentence

`_click_reload_example()` and `_click_last_example()` in `gui2/dps_example_field.py` change only the fields that are in the
stash. Reproduced in the review with the real classes: class example A has translation A; "Reload" of example B from
Pass2Add gives sentence B with translation A, and the old "anki" value stays too. It can be saved that way. The fault is
older than #61.

**Owner decision, open:** clear the fields missing in the stash, or leave them? Recommended: clear them when the reloaded
sentence is different, keep them when it is the same. For class examples these are translation, "extra" and "anki"; for
SBS examples chant and chapter.

## 2. OK in the search dialog can take the old example

`example_index` keeps the last choice, so OK in a second search dialog with nothing chosen takes the old number. In
`gui2/dps_example_field.py` and in upstream's `gui2/dpd_fields_examples.py`; propose it upstream too.

## 3. Files are not written safely

`gui2/dps_example_stash_manager.py` and `gui2/dps_test_manager.py` write in place, so a crash can leave half a file (part
of A8). `save_processed()` in `gui2/dps_process_corrections.py` already writes a temporary file first.

## 4. A damaged test file is not always reported

- `load_tests()` in `gui2/dps_test_manager.py` reads a cut-off last row with empty cells and reports nothing. Tried in the
  review.
- `InternalTestRow` in `db_tests/db_tests_manager.py` (upstream) turns a damaged `exceptions` cell into an empty list. The
  next "Add to Exceptions" would save it that way.

## 5. `load_corrections()` may fail for the primary user

In `gui2/corrections_manager.py` (upstream), `corrections_*.json` also matches `corrections_processed.json`, which is a
list, so `.items()` would fail. Read in the code, not run. User `deva` does not take this path.

## 6. Empty rows in the database

- **Owner step:** the 2,121 empty SBS rows (of 16,018) are still in the live database on 2026-12-28. After a backup run
  `uv run python scripts/change_in_db/delete_empty_sbs_rows.py`, then commit the TSV files separately.
- The `russian` table has 74 rows without content. The script handles only SBS. Not decided: whether to clean them too.

## 7. Owner check: save after the last review fix

"Update DB" now refuses to save if the form changed after the preview (`gui2/dps_view.py`). The app was not started after
this change. On the DPS tab open a word with "Next Note", run the tests, press "Update DB", then "Save". It must save and
must not say "Not saved: the form changed after the preview".

## Step to include in `plan.md`

- [ ] **Registry descriptions.** Compare `local_changes` and `watch_for` in
  `kamma/upstream_sync/registry.json` with the new code and correct them, for each changed file that has a
  description there. Here: `gui2/dps_example_field.py` (items 1, 2),
  `gui2/dps_example_stash_manager.py` (item 3), `gui2/dps_test_manager.py` (items 3, 4), and `gui2/dps_view.py` if
  item 7 leads to a change.
  Then run `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`. A pass is not enough: the
  validator does not notice an outdated description. Repeat this step after every later change to these files, also
  one the owner asks for while testing.
