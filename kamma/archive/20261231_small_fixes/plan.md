# Plan: Small faults left over from #61, #62 and the data-loss review

Spec: `spec.md` in this folder. Issues: #67 (A), #68 (B), #61 (C). Codes such as A1 refer to the spec.

## Working rules

- Confirm each fault in the code first. If it is not there any more, write that down and skip it.
- Failing test first, then the fix. Never test on the live `dpd.db`, the real Anki collection or the real TSV files.
- Do not change upstream files here (B2, C2 upstream part, C4 second point, C5). They go into task 4.1.

## Owner, before the start

- [x] **0.1 (C1)** Decided 2026-12-31: clear the fields missing in the stash when the reloaded sentence is different.
- [x] **0.2 (C7)** Do the check of "Update DB" in the app. If it fails, add a task to phase 3.
  Done 2026-12-31 by the agent: the real app with a hidden browser on a cloned database. "Next Note", tests, "Update DB",
  preview, "Save": four words saved, never "the form changed after the preview". Reload (3.1) and the search dialog (3.2)
  were run the same way, and the Russian pages of `pañca`, `posa 1.1` and `sandhi 1` were read from the running web app.
- [x] **0.3 (C6)** Run `scripts/cl_dps/dpd-build-db` and answer "y" to the backup question: since 2026-12-31
  `rebuild_db.sh` deletes the empty SBS rows just before that backup. → verify: the script reports 0 empty rows afterwards
  (`--dry-run`). The 74 empty Russian rows: translate them with `/translate`, do not delete (approved
  2026-12-31).
  Nothing separate to do: the script worked on a clone (2,121 rows), and the next rebuild with "y" runs it. The 74
  Russian rows are all in the normal `/translate` queue (903 words, operation 1).

## Phase 1: wrong results (Fast)

- [x] **1.1 (A1)** `card.lapse` → `card.lapses`. → verify: a new test sees the lapses reset.
- [x] **1.2 (A2)** Check whether the Russian TPR export needs the idiom and set tables. If yes, add `make_tpr`; if no, close.
  → verify: the answer is written here with the code that shows it.
  Closed, no change: `exporter/tpr/tpr_exporter_ru.py` reads only `DpdHeadword`, `DpdRoot` and `Lookup`, and neither it nor
  `tpr_headword_ru.jinja` names the idiom or set tables.
- [x] **1.3 (A3)** Find the code that writes the title, and keep the Pāḷi word.
  → verify: a new test, and the Russian page of `sandhi` shows `sandhi` in the title.
  Done in `ru_replace_abbreviations` (`tools/tools_for_ru_exporter.py`). Checked on the real tables, not on the running page.
- [x] **1.4 (A4, added 2026-12-31 on the owner's word)** Keep the Pāḷi forms in the table cells too.
  → verify: a new test, and a comparison of all inflection tables before and after.
  Done in the same function. All 80,294 tables: damaged cells 1,059 (80 words) → 0; the rest of every table is unchanged.

## Phase 2: release script (Fast)

- [x] **2.1 (B1)** Return `False` in the three cases and exit with 1. → verify: the "Done when" of B1.

## Phase 3: DPS tab (Pro)

- [x] **3.1 (C1)** Apply the decision of 0.1. → verify: a test for a different sentence and one for the same sentence.
  Done. If the example field is still empty, nothing is cleared: the values then belong to no old sentence.
- [x] **3.2 (C2)** Reset `example_index` when the dialog opens, in the fork file only.
  → verify: OK with nothing chosen in a second search changes nothing.
- [x] **3.3 (C3)** Write both files through a temporary file, as `save_processed()` does.
  → verify: a test in which the write fails leaves the old file whole.
- [x] **3.4 (C4)** `load_tests()` reports a cut-off last row. → verify: a test with a cut-off file.
  Done. The whole file then counts as unreadable, as with other damage, so the tests fail and no save is possible.

## Phase 4: upstream (Pro)

- [x] **4.1** Check in upstream's code, then draft one text for the owner to post: lapses in `exporter/anki/anki_updater.py`
  (line 422 has the same `card.lapse`), B2, C2, C4 second point, C5. Post nothing without the owner's word.
  Done: `upstream_text.md`, four faults. C5 is left out, see the spec.

## Before finishing

- [x] On each touched Python file: `ruff check --fix`, `ruff format`, `pyright`, `pyrefly`. For `gui2/` and `tests/` use
  `uv run pyright --project /dev/null <file>`. Run the named test files only.
  Left: two pyrefly `redundant-cast` warnings in `pat_for_anki.py`; pyright needs these casts.
- [x] **Registry descriptions.** Compare `local_changes` and `watch_for` in `kamma/upstream_sync/registry.json` with the new
  code and correct them, for each changed file that has a description there. Here: `db/families/family_idiom_ru.py` and
  `family_set_ru.py` (1.2), the file that writes the title (1.3), `gui2/dps_example_field.py` (3.1, 3.2),
  `gui2/dps_example_stash_manager.py` (3.3), `gui2/dps_test_manager.py` (3.3, 3.4), and `gui2/dps_view.py` if 0.2 leads to
  a change. Then run `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`. A pass is not enough: the validator
  does not notice an outdated description. Repeat this step after every later change to these files, also one the owner
  asks for while testing.
- [x] `git status --short` shows only files of this task. Prepare the commit message and stop.

## Leftovers

Owner, 2026-12-31: "fix all leftovers and finalize".

- Pāḷi in the cells of the Russian inflection tables. **Done:** task 1.4.
- "Update DB" could hang after a field was removed. **Done:** `gui2/flet_patch_dps.py`. It is a fault of Flet 1.0, whose
  code ends the connection of the desktop app too. Fixed in Flet 1.1.0: delete the patch when upstream updates Flet.
- Findings of the review. **Done:** see `review.md`.
- `scripts/work_with_csv/pat_for_anki.py` and its test also hold uncommitted work of another session
  (`part_hyphens_to_dashes`, from `20261229_notation_conversion` in study-tools). **Not ours to change.** Leave out of the
  commit: `_PART_WORD`, `part_hyphens_to_dashes`, the `df["pali"].map(…)` block and
  `test_part_hyphens_become_the_anki_dash_form`. Choosing whole hunks is not enough, the patch must be edited by hand.
