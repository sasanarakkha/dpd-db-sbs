# Spec: Audit of the fork-local code, December 2026

- **Status:** draft, not approved. Nothing below is implemented.
- **Origin:** audit of the fork-only parts of the repo on 2026-12-25, at commit `0068412a3`, upstream
  accepted at `8dd95f5c0`.
- **Plan:** `plan.md` in this folder.
- **To start:** move one phase at a time into its own thread in `kamma/threads/` after approval.
- **Phase 1 is now** `kamma/threads/20261226_fork_data_loss/`. A6 was dropped there: for username `deva` the delete button never deletes from the database.
- **GitHub issues:** https://github.com/sasanarakkha/dpd-db-sbs/issues/66 is the parent. Phase 1 is #60, 2 is #61, 3 is #62, 4 is #63, 5 is #64, 6 is #65.

**How sure each finding is**
- **[V]** read in the source or measured in the live database (read-only) by the main session.
- **[R]** reported by an audit agent and not read again. Check it before fixing.

No finding was reproduced against Anki or the live database. The failure cases come from reading the code.

## Verdict

The base is sound: registered shadows, a working sync, good tests around the sync tools. The weak points are:
1. A few scripts can lose data without stopping.
2. Shadow files copy far more of upstream than they change, so every sync costs more than it should.
3. No workflow runs the fork's tests.

Fix them in that order. Do not restructure before the data-loss fixes are in.

## Relation to other open work

- `kamma/drafts/20261225_sync_audit_fixes/` is a separate audit of the sync workflow, made the same day. It
  owns the submodule check, the fetch flag, the dead "new templates" check, the database protection for
  `sync-pro` and the sync figures. They are not repeated here. Section C lists only what it does not cover.
- **The two audits disagree on one point.** That one says "do not redesign" the sync until five syncs are
  recorded. This one measured that real git merges would work (C4). Proposal: follow the other audit now and
  take the C4 figures to the five-sync review.
- `20261223_auto_bold_examples` changes the DPS example field. Do E4 after it.
- `20261223_epitaka-ru` touches `make_ru_dpd.sh` and `tools_for_ru_exporter.py`. Do E3 and E5 after it.
- `20261116_ru-cognate` uses `backup_dps.py`. Tell that thread when Phase 1 changes it.

---

## A. Data loss: fix first

### A1. A missing CSV empties an Anki deck [V]
- **Where:** `scripts/export/sbs_anki_updater.py:488` returns an empty set when the CSV is missing. Line 781 then
  passes it to `delete_stale_csv_notes()` (line 541), which deletes every note not in the set.
- **Decks at risk:** Common Roots Pali Class, Grammar Pali Class, Pali Patimokkha Word By Word.
- **When:** `temp/anki_csvs/` was cleaned, and "need to make latest csv" was answered "n" in `update_decks.sh`.
  AGENTS.md calls `temp/` disposable, so this is easy to do.
- **Today:** the CSVs exist (2026-12-04). **Do not clean `temp/` before this is fixed.**
- **Related [V]:** `run_pipeline()` returns nothing when the backup or the opening fails, so the exit code is 0
  and `update_decks.sh:52` goes on to the next step.
- **Related [R]:** `update_from_db()` has the same weakness if the SBS table is empty.

### A2. Anki "revert" does not undo the update [V]
- `sbs_anki_updater.py:720` makes a backup, then changes the collection. `sbs_anki_move_grammar.py:233` makes a
  second backup of the changed collection. `sbs_anki_revert.py:31` restores the newest, which is the second.
- The first backup still exists in the backup folder, so a manual restore is possible.

### A3. Russian root meanings can be overwritten with blanks [V]
- `db/backup_tsv/backup_dps.py:121` prints red lines for empty values, but still writes `ru_roots.tsv`.
- **When:** `rebuild_db.sh` stops between `db_rebuild_from_tsv.py` (roots loaded without Russian) and
  `db_rebuild_from_tsv_dps.py`. On the next run you answer "y" to the backup question.
- The other three tables are protected, because an empty table stops their backup. Only git restores the roots.

### A4. The DPS tab can save word A's text onto word B [V]
- `gui2/dps_view.py:286` loads a word without clearing the form. `populate_dps_tab()` (`gui2/dps_fields.py:240`)
  writes a field only when the new word has a value.
- **When:** you open B without saving or clearing A, and B has no Russian row (826 words) or no SBS row (73,858
  words). A's text stays in the fields, and Update DB writes it to B.
- **What limits it:** the form is cleared after a successful save, and the preview shows the leftover text.

### A5. Skipped additions keep their temporary ID [V]
- `scripts/change_in_db/apply_all_additions.py:98` skips an addition when its lemma exists, and does not remap its
  temporary ID in the TSV files. Its rows are then dropped at rebuild, or attach to the word that now has that ID.
- `tamil.tsv` is never remapped: line 29 lists only Russian and SBS. `additions_processor.py:138-141` has the same gap.
- Line 40 runs `strip()` on physical lines, so text inside multi-line cells can change. [R]: one SBS and one
  Russian cell change today.
- **Today:** `additions.json` and `additions_deva.json` are empty, so nothing is exposed now.

### A6. Deleting a word leaves its SBS, Russian and Tamil rows [V]
- `gui2/database_manager.py:1027` (upstream file) deletes only the headword. Foreign keys are not enforced.
- `get_next_id()` is the highest ID plus one. After deleting the newest word, the next new word gets the same ID
  and inherits the old rows. There are no orphan rows today.

### A7. The rebuild checks the TSV files too late [V]
- `rebuild_db.sh` drops the database first. Missing files, duplicate IDs and wrong columns in the fork's TSV files
  are found only afterwards, in `db_rebuild_from_tsv_dps.py`.
- Unmatched SBS rows are removed after a question. Unmatched Russian and Tamil rows are removed from the TSV files
  without one (lines 92-130).
- Answering "n" to the backup question and "y" to the rebuild loses every edit since the last backup.

### A8. TSV and JSON files are not written safely [V]
- `backup_dps.py`, `apply_all_additions.py`, `additions_processor.py`, `db_rebuild_from_tsv_dps.py`,
  `dps_process_additions.py`, the stash managers and `dps_test_manager.py` open the real file for writing. A crash
  halfway leaves it cut off.
- **A sure case:** `gui2/dps_process_additions.py:128` sorts a mix of numbers and text and stops with `TypeError`
  after the file is already emptied. Stored IDs are numbers; two waiting additions (`90442`, `90453`) have text
  IDs. `dps_process_corrections.py` already solves this with `_normalize_id()`.

---

## B. Wrong results

### GUI
- **B1 [V]** Edits to `extra_source`, `extra_sutta` and `extra_example` are lost. The DPS tab shows the fields, but
  the prefix lists in `dps_view.py:621` and `dps_preview.py:43` have no `extra_`. 7,274 rows use them.
  *Owner decision 1.*
- **B2 [V]** DPS and Pass2Add share one stash file. `dps_example_stash_manager.py:13` uses upstream's path, although
  `DPSPaths.example_stash_json_path` exists. Both use the keys `last` and `stash`, in different formats.
- **B3 [V]** An unreadable test file counts as "All tests passed". `dps_test_manager.py:92-97` hides every error and
  returns no tests. `add_exception()` (line 504) returns `True` even when saving failed.
- **B4 [V]** Changing `class_example_translation` changes every row with the same old text (`dps_view.py:603`). 25
  translations are shared by different sentences, 166 rows in total. The preview does not say so.
- **B5 [V]** Every save creates an SBS row, even an empty one (`dps_view.py:579`). This probably explains the 2,121
  rows with no content.
- **B6 [V]** `sbs_class`, `class_anki` and `sbs_index` are number columns that also hold empty text (4,602, 11,865
  and 12,473 rows). The "Next Note" filter `sbs_index != 0` (`dps_view.py:378`) therefore accepts empty values.
- **B7 [R]** A second comment on a word already processed is never shown, because only the word ID is remembered.
- **B8 [R]** `dps_id` can be edited, and passed tests stay valid after a field is edited. A changed ID writes the
  form to another word.
- **B9 [R]** Upstream fixes missing in `dps_example_field.py`: OK with no example chosen fails, Enter loses focus in
  the bold field, tool rows do not wrap at half-screen width.

### Webapp
- **B10 [V]** Russian suggestions are almost empty. `exporter/webapp/preloads_ru.py` asks for keys with an English
  **and** a Russian entry: 3 of 33,875.
- **B11 [V]** 25 words with several links show one broken link. The fork added `"link"` to `convert_newlines()` in
  `exporter/webapp/data_classes.py`, so `link_list` can no longer split them.
- **B12 [V]** Bold search on the SBS page answers in Russian. `static/app.js:382` always calls `/bd_search`, which
  renders the Russian template.
- **B13 [R]** The Russian grammar table translates two Pāḷi headwords, `ve` and `sandhi`, as if they were grammar
  terms (`data_classes_ru.py:133`).

### GoldenDict and Anki
- **B14 [V]** The last credit, Sāsanarakkha Buddhist Sanctuary, is never shown in the RU and SBS help
  (`export_help_ru.py:326`, `export_help_sbs.py:332`). Upstream fixed this with `list_open`.
- **B15 [R]** The Russian GoldenDict has no "cite" entry. Upstream and SBS have one.
- **B16 [R]** `family_idiom_ru.py` and `family_set_ru.py` do not run when only `make_ebook` is on. Upstream does.
- **B17 [R]** `anki_csv.py` can combine source, sutta and example from different places (3 words).
  `dps_anki_updater.py:209` compares a number with text, so "deleted" is always 0. `sbs_anki_updater.py:364` sets
  `card.lapse` instead of `lapses`.
- **B18 [V]** `needs_sbs_example_button` in `db/models.py` checks chapter 1 for example 2. No row is affected today.

---

## C. Sync and CI

- **C1 [V]** Nothing warns before a local edit to an unregistered upstream file is overwritten. Overwriting is your
  rule (`decision_history.md`), so only a warning is missing, not protection.
- **C2 [R]** `validate_registry.py` accepts paths that do not exist, a misspelled category and a missing `sync_rule`.
  Dead entries today [V]: `exporter/goldendict/templates/sbs_example.html`, `scripts/other/`.
- **C3 [V]** No workflow runs tests or the registry validator. `typecheck.yml` runs on pushes to `main` and on pull
  requests, so never on a push to `sbs-ru`.
- **C4 [V]** Real git merges would work. The December sync (569 files) replayed as a normal merge gave 31 conflicts:
  21 in `kamma/` and `conductor/`, 4 submodules, 6 in code or settings. *Parked; see "Relation to other open work".*
- **C5 [V]** `anki_release.yml` cannot finish. It calls `scripts/work_with_csv/xlsx2csv.py`, deleted on 2026-11-11.
  Removing that step is not enough: `pat_for_anki.py` now reads a file from the study-tools repo, which the
  workflow does not check out. *Owner decision 3.*
- **C6 [V]** `jlumbroso/free-disk-space@main` is not pinned in `anki_release.yml`, `ru_release.yml` and `ru_release_kindle.yml`,
  which use `GH_PAT`.

---

## D. Cleanup

- **D1 [V]** `archive/dps`: 1,161 files, 90 MB. 1,126 are already in upstream's history; the other 35 are in the
  fork's own history. No live code uses it. *Owner decision 2.*
- **D2 [V]** `scripts/dps_archive`: 106 files. Used only by three tests of retired scripts. *Owner decision 2.*
- **D3 [V]** 49 of 144 attributes in `tools/paths_ru.py` and 45 of 103 in `tools/paths_dps.py` are used nowhere.
- **D4 [V]** Unused code: `exporter/webapp/static/tabs.js`, `sort_tests_by_name`, `load_tests_compat` and
  `show_failures_compat` in `dps_test_manager.py`, `headword_original` in `dps_view.py`. [R]: also `status.html` and
  `bold_definitions.html` in `sbs_templates` (keep the second if B12 uses it).
- **D5 [R]** Ten state files in `gui2/data` are both tracked and ignored.
- **D6 [V]** Local disk only: `dpd_operations.log` 174 MB, `temp/` 217 MB, 523 MB of garbage in `.git`.
- **D7 [V]** Two rules disagree. `kamma/workflow.md:139` says `kamma/archive/` is never committed; `guide.md:355` says
  to `git mv` threads there and force-add files (35 are tracked). `workflow.md:101` asks for updates in `docs/`,
  which AGENTS.md reserves for upstream.
- **D8 [R]** 14 pages in `docs_rus` are older than a later change to the English page. The largest: features, Dhamma
  Gift, Kindle, build_db, abbreviations.

**Russian TPR exporter: no action.** The audit first suggested retiring it. The registry already says to archive it
when upstream deletes `exporter/tpr/`, after the end of 2026. Follow that.

---

## E. Structure

Principle: **a shadow imports upstream and overrides only the local part.** `KindleDataRu` already works this way.
Then upstream fixes arrive by themselves, and there is less to compare at each sync.

- **E1. One module for fork TSV files, `tools/fork_tsv.py`.** Four scripts write these files in four ways. One place
  for the table list, safe writing, a check for sudden row loss, and ID replacement. Part of Phase 1.
- **E2. SBS webapp templates [V].** 18 of 30 are identical to upstream, 10 differ by a few lines, and only
  `dpd_headword.html` and `home.html` really differ. Look in `sbs_templates` first, then in upstream's `templates`.
- **E3. Path classes.** Remove unused attributes. Let `RuPaths` inherit from `ProjectPaths` and keep only what differs.
- **E4. DPS GUI classes.** Subclass `ExampleStashManager` and the dialog part of `GuiTestManager`. Let
  `DpsExampleField` reuse upstream's constructor. Move database writes from `dps_view.py` to `dps_db_helpers.py`.
- **E5. Help exporters.** One shared RU/SBS module that calls upstream's `add_thanks`, `add_bibliography` and
  `add_citation`. It also fixes B14 and B15 for good.
- **E6. Anki rows.** `get_example_for_class`, `get_paritta_source` and `get_feedback` exist in both `anki_csv.py` and
  `sbs_anki_deck_config.py` [V], and the copies already differ [R]. Move them to one module.

Options considered for the shadows:
1. Keep full copies: no work now, the same cost at every sync.
2. **Override only the local part (recommended).**
3. One language setting for all exporters: cleanest, but too large a rewrite now, and far from upstream's shape.

---

## Owner decisions

**Answered 2026-12-27:** the owner accepted the recommendations for 1-4. 5 is no longer needed, because A6 was dropped.

1. **Extra fields (B1):** save them from the DPS tab, or make them read-only? Recommended: save them.
2. **Archives (D1, D2):** delete both after a git tag? Recommended: yes. First check that no other repo or server
   uses them.
3. **`anki_release.yml` (C5):** Done 2026-12-27: removed; see `kamma/drafts/20261227_release_and_rebuild_fixes/`. Was: repair or remove? You already build the decks on your computer with
   `update_decks.sh`. Recommended: remove. A repair needs a checkout of study-tools.
4. **Class translations (B4):** when the text is shared, update all rows, only rows with the same sentence, or ask?
   Recommended: only rows with the same sentence, and show the number in the preview.
5. **Deleted words (A6):** a database trigger in `db/models.py`, or an edit in upstream's `database_manager.py`?
   Recommended: the trigger. `db/models.py` is already a registered local file, so the sync gets no new exception.

## Not proposed

- Splitting the SBS table into smaller tables. The cost is larger than the gain.
- Simplifying `determine_sbs_class()`. It is complex because the grammar rules are, and it has tests.
- Protecting the 15 changed `gui2` files missing from the registry. They match your merged upstream PR #306 line for
  line and will be the same after the next sync.

## Not checked

- The running GUI, webapp and exporters. Anki itself.
- The inside of `kamma/translate`, `scripts/rus_exporter` and `scripts/ru_cognate`.
- Whether study-tools, dpd-pali-courses or a server uses files listed in section D.
- Raw HTML and SQL in the exporters were not reviewed for unsafe values.

## Confidence

8/10 for the findings. 6/10 for how much work the structure changes will save; one converted group (E2) would show it.
