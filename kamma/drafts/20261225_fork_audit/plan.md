# Plan: Fixes from the fork audit, December 2026

Spec: `spec.md` in this folder. Codes such as A1 and B10 refer to it. Status: draft, not approved.

Each phase is one thread and can be approved alone.

| Phase | Content | Tier | Needs |
|---|---|---|---|
| 1 | Data loss, A1-A8 and E1 | Pro | decision 5 |
| 2 | DPS tab, B1-B9 | Pro | decisions 1 and 4; Phase 1 for the safe writer |
| 3 | Webapp, GoldenDict, Anki results, B10-B18 | Fast | nothing |
| 4 | CI and registry checks, C1-C3, C5, C6 | Fast | decision 3 |
| 5 | Cleanup, D1-D8 | Fast | decision 2; Phase 1 before touching `temp/` |
| 6 | Structure, E2-E6 | Pro | Phases 1-3; open threads named in the spec |

## Working rules

- Find anchors by the quoted text, not by line number. Line numbers are from 2026-12-25.
- Items marked [R] in the spec: confirm in the code first. If the finding is wrong, write that down and skip it.
- Failing test first, then the fix. Run only the named test files, never the full suite.
- Never test on the live `dpd.db`, the real Anki collection or the real TSV files. Use `tmp_path` or a copy.
- Every touched Python file passes `ruff check --fix`, `ruff format`, `pyright` and `pyrefly`. For files under `gui2/`
  and `tests/` use `uv run pyright --project /dev/null <file>`.
- Any new, renamed or removed fork file: update `registry.json` in the same change, then run
  `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`.
- Do not touch `resources/`, `gui2/data/*.json` or other open threads.

---

## Phase 1: Data loss

### 1.1 Anki: never delete because a file is missing (A1)
- [ ] **Tests first**, in `tests/test_sbs_anki_updater_values.py`:
  - a CSV of a CSV-fed deck is missing → the run stops, no note is deleted, exit code 1
  - the CSV has only a header → the same
  - one of the three files in `GRAMMAR_CSV_MODELS` is missing → the same
  - a normal CSV with one row removed → exactly one note is deleted, so the normal cleanup still works
- [ ] **Check before the backup:** in `run_pipeline()` check every `DECKS` entry with `source == "csv"`. For the grammar
  deck use the keys of `GRAMMAR_CSV_MODELS`. Report all missing or empty files together.
- [ ] **Second guard** in `delete_stale_csv_notes()`: refuse when `csv_keys` is empty, or when more than 20% of the deck
  would go. Add `--allow-mass-delete` for a wanted large change.
- [ ] Same guard in `update_from_db()` for an SBS table without content.
- [ ] `run_pipeline()` returns success or failure, `main()` exits with 1 on failure, and `update_decks.sh` gets
  `|| exit 1` after the updater and after `sbs_anki_templates.py`.
  → verify: the tests above, plus `tests/test_sbs_anki_backup.py`.

### 1.2 Anki: one backup per run (A2)
- [ ] **Test first**, in `tests/test_sbs_anki_move_grammar.py`: with `--no-backup` no backup is made; without it one is.
- [ ] Add `--no-backup` to `sbs_anki_move_grammar.py` and use it in `update_decks.sh`, where the updater has just made
  one. Running the script alone still makes a backup.
- [ ] `sbs_anki_revert.py` prints the name and time of the backup and asks before restoring.
  → verify: on a **copy** of the collection run updater, move and revert. The result has the note count of the start.

### 1.3 One safe module for the fork's TSV files (E1, A8)
- [ ] **Tests first**, new `tests/tools/test_fork_tsv.py`:
  - a write that fails halfway leaves the old file unchanged
  - a cell with a line break and spaces at its ends survives read and write unchanged
  - a table that lost more than 5% of its rows, or of the filled values in one column, is refused
  - replacing an ID with one that already exists in the file is refused
- [ ] Create `tools/fork_tsv.py` with:
  - the table list: Russian, SBS, Tamil, Russian roots, each with path, key column and model
  - `write_tsv()`: write a temporary file in the same folder, then `Path.replace()`
  - `check_not_shrunk()`: compare with the current file
  - `remap_ids()`: with the `csv` module, never on raw lines
- [ ] Add it to `unique_paths` in `registry.json`.

### 1.4 Backup (A3)
- [ ] **Test first**, new `tests/db/backup_tsv/test_backup_dps.py`: all Russian root meanings empty → file unchanged,
  exit code 1; normal data → written; a new column in the model → appears in the file.
- [ ] `backup_dps.py` uses `write_tsv()` and `check_not_shrunk()` for all four tables. On refusal, exit with 1. Then
  `set -e` stops `rebuild_db.sh`.
- [ ] Check `scripts/cl_dps/dpd-kamma-sync`, which also calls it. Add `tamil.tsv` to `git_commit_dps()`, or remove that
  function if nothing calls it.
  → verify: run the backup into a temporary folder and compare with the current TSV files. Only rows edited since the
  last backup differ.

### 1.5 Additions (A5)
- [ ] **Tests first**, in `tests/scripts/change_in_db/test_apply_all_additions.py`:
  - existing lemma, and that word has no row → the row moves to the existing ID
  - existing lemma, and that word already has a row → stop and name both
  - a Tamil row is remapped
- [ ] `apply_all_additions.py` and `additions_processor.py` use `remap_ids()` for Russian, SBS and Tamil.
- [ ] Skipped additions with rows in any table are listed at the end, not only in passing.
  → verify: `uv run pytest tests/scripts/change_in_db/test_apply_all_additions.py
  tests/scripts/work_with_csv/test_additions_processor.py -v`

### 1.6 Rebuild (A7)
- [ ] Move the checks out of `db_rebuild_from_tsv_dps.py` into a function in `tools/fork_tsv.py` with a small command:
  files exist, columns match the models, no duplicate IDs.
- [ ] `rebuild_db.sh` runs it **before** `db_rebuild_from_tsv.py`. Unmatched IDs can only be checked afterwards.
- [ ] If the backup question is answered "n", say how many rows differ from the TSV files and ask again before the
  rebuild.
- [ ] Unmatched rows: use one question for all three tables, only when a person is at the terminal. In CI, skip the rows
  but never rewrite the TSV files. `ru_release.yml` and `ru_release_kindle.yml` run this script.
- [ ] Line 52 is `pr.yes` without brackets and does nothing. Make it `pr.yes("ok")` and check its `green_tmr` pair.
  → verify: `tests/scripts/bash/test_rebuild_db.py`, then one real rebuild **by the owner** after a commit.

### 1.7 DPS tab loads a clean form (A4)
- [ ] **Test first**, in `tests/gui2/test_dps_view.py`: load a word with Russian and SBS rows, then one without. All
  `dps_ru_*`, `dps_sbs_*`, example and `dps_suggestion` fields are empty, and the preview shows nothing from the first.
- [ ] In `_click_edit_headword()` call `self.dps_fields.clear_all_fields()` just before `populate_dps_tab()`. It exists but
  is unused, so check that it covers every field type, including dropdowns.
  → verify: the test, then by hand: open A, open B, change the filter, save B.

### 1.8 Deleted words (A6, decision 5)
- [ ] **Test first**, new `tests/db/test_delete_word_cleanup.py` on a temporary database: deleting a headword removes its
  SBS, Russian and Tamil rows; other rows stay.
- [ ] Recommended: a SQLite trigger created together with the table in `db/models.py`. Existing databases need it once,
  after a backup.
- [ ] Add a check for rows without a headword to `db_tests/sbs_consistency_tests.py`.
- [ ] Update the `db/models.py` entry in `registry.json`.

### 1.9 Additions review script (A8)
- [ ] **Test first**, in `tests/gui2/test_dps_process_additions.py`: processed IDs are numbers, the new one is text → saved.
- [ ] Use the same `_normalize_id()` as `dps_process_corrections.py`, and a safe JSON write.

---

## Phase 2: DPS tab

All tests go in `tests/gui2/test_dps_view.py` unless named.

- [ ] **2.1 Extra fields (B1, decision 1).** One shared prefix list, imported by view and preview, so they cannot differ.
  Test: every `ALL_DPS` field that exists in the SBS or Russian table is either saved or on a named read-only list.
- [ ] **2.2 Stash (B2).** Pass `DPSPaths().example_stash_json_path` in `dps_fields.py`. Test: a Pass2Add save does not
  change a DPS stash.
- [ ] **2.3 Tests that cannot load (B3).** `load_tests()` reports the error and the run fails with a clear message. No
  tests also counts as a failure. `add_exception()` returns the real result of saving.
- [ ] **2.4 Class translations (B4, decision 4).** Use the same sentence as the condition, and show the number of rows in
  the preview.
- [ ] **2.5 Empty rows (B5, B6).** Create an SBS or Russian row only when a field has a value. Write `None` or a number to
  number columns, never `""`. First search for code that compares these columns with `""`.
- [ ] **2.6 Old data (B5, B6).** A one-time script with `--dry-run`, run by the owner after a backup: remove the 2,121 empty
  SBS rows and clean the three number columns. The TSV files change, so commit them separately.
- [ ] **2.7 [R] items (B7, B8, B9).** Confirm first. Then: remember the ID with the comment, make `dps_id` read-only, reset
  `tests_passed` on every edit, bring over the three upstream fixes.
  → verify: the named tests, then the DPS tab at full and half width.

---

## Phase 3: Webapp, GoldenDict and Anki results

- [ ] **3.1 (B10)** `preloads_ru.py`: use `or_(Lookup.epd != "", Lookup.rpd != "")`. Correct the registry text, which
  describes something else. Test: a Russian-only and an English-only key are both found.
- [ ] **3.2 (B11)** Remove `"link"` from `convert_newlines()`. Test with word 9115: several links, no `<br>` inside one.
- [ ] **3.3 (B12)** Add `/sbs/bd_search`, sharing one function with `/bd_search`, and call it from `app.js` on SBS pages.
  It uses `sbs_templates/bold_definitions.html`.
- [ ] **3.4 (B14)** Copy upstream's `list_open` logic for thanks and bibliography into both help exporters. Test: the last
  row of the file is in the output. E5 replaces this later.
- [ ] **3.5 (B13, B15, B16, B17)** Confirm each, then fix each with its own test.
- [ ] **3.6 (B18)** Check chapter 2 for example 2 in `db/models.py`.
  → verify: the named tests, then open `/`, `/sbs` and the bold search of both, and build both GoldenDicts once.

---

## Phase 4: CI and registry checks

Do the five fixes in `20261225_sync_audit_fixes` first or together. They touch the same files.

- [ ] **4.1 (C3)** New `.github/workflows/fork_checks.yml` on pushes to `sbs-ru`: ruff, the registry validator and a named
  list of fork tests that need no database. Register it in `unique_paths`.
  → verify: a branch with a wrong registry path fails; the clean branch passes.
- [ ] **4.2 (C1)** Stage 1 lists upstream files that differ from the last accepted commit and are not registered, with the
  last commit that changed them. Warning only.
  → verify: at the current commit it lists the 15 `gui2` files of PR #306. After the next sync it lists none.
- [ ] **4.3 (C2)** `validate_registry.py` fails on a missing path, an unknown category and a missing `sync_rule`. Allow
  runtime paths such as `temp/anki_decks/` by name. Remove the dead entries.
  → verify: one bad-input test for each case, and the real registry passes.
- [x] **4.4 (C5, decision 3)** Done 2026-12-27: removed; see `kamma/drafts/20261227_release_and_rebuild_fixes/`. Was: Remove `anki_release.yml` and its registry entry. If you keep it: remove the two XLSX steps
  and check out study-tools so that `pat_for_anki.py` finds its file.
- [ ] **4.5 (C6)** Pin `free-disk-space` to a commit in the fork's workflows.

---

## Phase 5: Cleanup

- [ ] **5.1 (D1, D2, decision 2)** Search study-tools, dpd-pali-courses and the server scripts for both paths. Tag the
  commit `before-archive-cleanup`. Delete both folders and the three tests in `tests/scripts/dps_archive/`.
  Update every place that names them: AGENTS.md, `.pre-commit-config.yaml`, `kamma/tech.md`, `guide.md`,
  `archive_improvements.md`, `stage1.py`, `sync_thread_plan.md`, `registry.json`, `scripts/work_with_csv/README.md`,
  `test_shadow_cleanup.py`, `test_upstream_sync_docs_policy.py`.
  New rule: retired files are deleted, and git keeps them.
  → verify: no live file names either folder, and the two test files pass. The checkout is 91 MB smaller; `.git` is not.
- [ ] **5.2 (D4)** Remove the unused code. Search by name first, including templates and `getattr`.
- [ ] **5.3 (D5)** `git rm --cached` the ten state files, after the owner confirms that no second computer gets them
  through git.
- [ ] **5.4 (D7)** Make `kamma/workflow.md` agree with `guide.md` on `kamma/archive/`, and with AGENTS.md on `docs/`.
- [ ] **5.5 (D8)** Add the 14 pages to `docs_translation_queue.md`.
- [ ] **5.6 (D6)** Owner, on this computer: delete the log, look through `temp/` **after Phase 1**, then `git gc` with no
  other session running.

---

## Phase 6: Structure

One group per thread. Before each: save the current output as a reference. After: the output is identical, except for
changes named in the thread.

- [ ] **6.1 SBS webapp templates (E2).** The trial for the whole idea. Use Jinja's `ChoiceLoader`. Delete the 18 identical
  files, then look at the 10 small differences one by one.
  → verify: every SBS page gives the same HTML as before. Note the lines removed, to test the 6/10 estimate.
- [ ] **6.2 Path classes (E3, D3).** Remove unused attributes first, then inherit. Look out for `RuPaths` names that also
  exist in `ProjectPaths` with another value.
  → verify: print all paths before and after; only removed names differ.
- [ ] **6.3 Help exporters (E5).** → verify: the help entries are identical after Phase 3.
- [ ] **6.4 DPS GUI classes (E4).** After `20261223_auto_bold_examples`. Stash manager, then database helpers, then test
  dialogs, then the example field. Stop if upstream's class has to be edited.
- [ ] **6.5 Anki rows (E6).** Compare both versions of each function and ask the owner which result is right where they
  differ.
- [ ] **6.6** Update `registry.json` and `tests/test_shadow_parity.py` for each converted file.

**Parked:** real git merges for the sync (C4). Take the figures to the five-sync review. The steps would be: check the
registered upstream files against `8dd95f5c0`, record that commit with `git merge -s ours` on a trial branch, then
compare one normal merge with one normal sync.

---

## For every phase

- [ ] Ruff, format, pyright and pyrefly on the touched files; the named tests; the registry validator.
- [ ] `git status --short` shows only files of the phase.
- [ ] Prepare the commit message and stop. The owner commits.
