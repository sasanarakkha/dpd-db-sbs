# Spec: Small faults left over from #61, #62 and the data-loss review

- **Issues:** https://github.com/sasanarakkha/dpd-db-sbs/issues/67 (part A),
  https://github.com/sasanarakkha/dpd-db-sbs/issues/68 (part B),
  https://github.com/sasanarakkha/dpd-db-sbs/issues/61 (part C)
- **Merged 2026-12-31** from the drafts `4_20261227_wrong_results_leftovers`, `5_20261227_release_and_rebuild_fixes`
  (its item 1, Anki decks on GitHub, is in `20261231_fork_cleanup`) and `8_20261228_dps_tab_leftovers`.
- **Origin:** `review.md` of `20261227_wrong_results`, `20261226_fork_data_loss` and `20261227_dps_tab_data`.
- **Plan:** `plan.md` in this folder. **Approved** by the owner on 2026-12-31.

Seen in the code again on 2026-12-31: A1, the missing `make_tpr` in A2, and B2. The other items were not checked again.

## A. Wrong results (#67)

### A1. Lapses are not reset in the DPS updater

`update_deck` in `scripts/export/dps_anki_updater.py` sets `card.lapse = 0`. The field is `card.lapses`, so nothing is
reset when a DPS card changes deck. The SBS updater had the same fault, fixed in #62. The run B review also reports it in
upstream's `exporter/anki/anki_updater.py`; if that is right, propose it upstream.

### A2. The Russian family builders ignore `make_tpr`

`db/families/family_idiom_ru.py` and `family_set_ru.py` do not run when only `make_tpr` is on. Upstream's builders do.
Not checked: whether the Russian TPR export needs these tables. Check that first; if it does not, close this item.

### A3. The Russian inflection title still translates the headword

On the Russian page, the inflection table of `sandhi` begins with "сандхи ¹ это i муж класс склонения". The Pāḷi word
should stay `sandhi`. #62 (B13) fixed the same fault in the grammar table only. Not checked: which code writes this title.

### A4. The Russian inflection table translates Pāḷi forms in the cells

Added 2026-12-31. Owner: "If you can fix leftovers and they're related to this thread, please fix it".
A stem or an ending that looks like an abbreviation was translated: `pañcabhi` (`pañca`, 39751) became `pañcабхи`.
The forms in the cells must stay Pāḷi; row labels, column heads and hover texts stay Russian.

## B. Release and rebuild (#68)

### B1. `pat_for_anki.py` reports success when it fails

- `process_patimokkha_csv()` in `scripts/work_with_csv/pat_for_anki.py` prints a red message and returns if the source TSV
  is missing or unreadable, or if the CSV cannot be written. The script still exits with 0.
- `update_decks.sh` has `|| exit 1` after it, which therefore never triggers. The update goes on with the older CSV. No notes
  are lost, but the deck is out of date.

**Fix:** return `False` in these three cases and exit with 1, as `sbs_anki_updater.py` does.

**Done when:** a new test for each of the three cases fails before the fix and passes after it, and the existing tests in
`tests/scripts/work_with_csv/test_pat_for_anki.py` still pass.

### B2. A `.DS_Store` file stops the rebuild halfway

- `get_sc_file_list()` in `db/variants/extract_variants_from_sc.py` takes every file under
  `resources/sc-data/sc_bilara_data/variant/pli/ms` and reads it as JSON. macOS Finder creates `.DS_Store` files there; two
  existed on 2026-12-27 (in `ms/` and `ms/sutta/`), none on 2026-12-28.
- `rebuild_db.sh` then stops after the database was dropped. The TSV files are not harmed.

**By hand, before a rebuild:** look for these files again and delete them. Finder can create them at any time.

**Lasting fix:** `rglob("*.json")` instead of `rglob("*")`. The file is upstream's and the same there, so propose it upstream
instead of changing it only in the fork.

**Done when:** with a `.DS_Store` file in a test folder, the function returns only the JSON files.

## C. DPS tab (#61)

### C1. "Reload" and "Last" keep old values beside a new sentence

`_click_reload_example()` and `_click_last_example()` in `gui2/dps_example_field.py` change only the fields that are in the
stash. Reproduced in the review with the real classes: class example A has translation A; "Reload" of example B from
Pass2Add gives sentence B with translation A, and the old "anki" value stays too. It can be saved that way. The fault is
older than #61.

**Owner decision, 2026-12-31:** clear the fields missing in the stash when the reloaded sentence is different, keep them
when it is the same. For class examples these are translation, "extra" and "anki"; for
SBS examples chant and chapter.

### C2. OK in the search dialog can take the old example

`example_index` keeps the last choice, so OK in a second search dialog with nothing chosen takes the old number. In
`gui2/dps_example_field.py` and in upstream's `gui2/dpd_fields_examples.py`; propose it upstream too.

### C3. Files are not written safely

`gui2/dps_example_stash_manager.py` and `gui2/dps_test_manager.py` write in place, so a crash can leave half a file (part
of A8). `save_processed()` in `gui2/dps_process_corrections.py` already writes a temporary file first.

### C4. A damaged test file is not always reported

- `load_tests()` in `gui2/dps_test_manager.py` reads a cut-off last row with empty cells and reports nothing. Tried in the
  review.
- `InternalTestRow` in `db_tests/db_tests_manager.py` (upstream) turns a damaged `exceptions` cell into an empty list. The
  next "Add to Exceptions" would save it that way.

### C5. `load_corrections()` may fail for the primary user

In `gui2/corrections_manager.py` (upstream), `corrections_*.json` also matches `corrections_processed.json`, which is a
list, so `.items()` would fail. Read in the code, not run. User `deva` does not take this path.
**Closed 2026-12-31:** not an upstream fault. `corrections_processed.json` exists only in this fork, and nobody here uses
the path of the primary user.

### C6. Empty rows in the database

- **Owner step:** the 2,121 empty SBS rows (of 16,018) are still in the live database on 2026-12-28. After a backup run
  `uv run python scripts/change_in_db/delete_empty_sbs_rows.py`, then commit the TSV files separately.
- **Since 2026-12-31** `scripts/bash/rebuild_db.sh` runs this script just before the backup.
- The `russian` table has 74 rows without content. The script handles only SBS. Decided
  2026-12-31: translate them with `/translate`, do not delete them.

### C7. Owner check: save after the last review fix

"Update DB" now refuses to save if the form changed after the preview (`gui2/dps_view.py`). The app was not started after
this change. On the DPS tab open a word with "Next Note", run the tests, press "Update DB", then "Save". It must save and
must not say "Not saved: the form changed after the preview".
