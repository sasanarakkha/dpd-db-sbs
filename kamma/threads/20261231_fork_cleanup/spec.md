# Spec: Remove old files and unused code

- **Issue:** https://github.com/sasanarakkha/dpd-db-sbs/issues/64
- **Origin:** audit of the fork-local code (parent issue #66), 2026-12-25 at commit `0068412a3`.
- **Needs:** #60 (done). **Tier:** Fast.
- **Plan:** `plan.md` in this folder.
- **Merged 2026-12-31:** the draft `6_20261227_fork_cleanup`, the thread `20261228_fork_ci_checks_leftovers` (issue
  https://github.com/sasanarakkha/dpd-db-sbs/issues/63) and item 1 of the draft `5_20261227_release_and_rebuild_fixes`
  (issue https://github.com/sasanarakkha/dpd-db-sbs/issues/68).

**How sure each finding is**
- **[V]** read in the source or measured in the live database (read-only) by the main session.
- **[R]** reported by an audit agent and not read again. Check it before fixing.

No finding was reproduced against Anki or the live database. The failure cases come from reading the code.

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
  **Outdated, 2026-12-31:** `kamma/workflow.md` was rewritten and no longer has either rule. No action.
- **D8 [R]** 14 pages in `docs_rus` are older than a later change to the English page. The largest: features, Dhamma
  Gift, Kindle, build_db, abbreviations.
  **Moved** to `20261228_sync_audit_fixes_leftovers`.

**Russian TPR exporter: no action.** The audit first suggested retiring it. The registry already says to archive it
when upstream deletes `exporter/tpr/`, after the end of 2026. Follow that.

## Left over from #60

- `git_commit_dps()` is unused.

## Owner decisions

**Answered 2026-12-27:** the owner accepted the recommendation.

2. **Archives (D1, D2):** delete both after a git tag? Recommended: yes. First check that no other repo or server
   uses them.

**Answered 2026-12-31**, when the owner approved the thread:

- **5.1:** go ahead, if no server uses the folders. `tests/test_shadow_cleanup.py` retires files with `git rm`, tracked files only.
- **5.2:** the SBS `bold_definitions.html` is in use (`main_ru.py`, `templates_sbs`) and stays.
- **5.3:** "there is no second computer". Stop tracking the ten files.
- **5.7, 5.8:** "if tests are not in use - remove - if in use - repare". In use means: the code it tests is in use.
- **5.9:** keep the macOS runner and try once more with the next push.
- **5.10:** move to the small steps in `kamma/roadmap.md`.
- **5.11 (G):** give up the Anki build on GitHub. Check each file for other uses, then remove it with its tests.
- **D3:** left for `20261231_copy_less_upstream` (6.2).

## T. Tests and workflow, left over from #63

From `kamma/archive/20261228_fork_ci_checks/`. Item 5 of that list is in `20261228_sync_audit_fixes_leftovers`.

- **T1.** **Workflow not run on GitHub.** `.github/workflows/fork_checks.yml` passed only in a clean local clone. High
   confidence that it is still unchecked. Check the run after the owner's push.
- **T2.** **Six fork test files fail**, also in the normal checkout: `test_move_decks`, `test_common_roots_anki_test_field`,
   `test_common_roots_export`, `test_dps_logic`, `test_readme_standards`, `test_ask`. Seen on 2026-12-28; causes not
   examined. They are not in the workflow. Known: `test_common_roots_anki_test_field` fails with a `TypeError` in
   `scripts/export/anki_csv.py`.
- **T3.** **Five fork test files import code that does not exist:** `test_check_readmes`, `test_generate_draft`,
   `test_list_dirs`, `test_model_eval`, `test_tpr_exporter_ru`. Seen on 2026-12-28. They are not in the workflow.
- **T4.** **Pinned disk cleanup action not run** in `ru_release.yml` and `ru_release_kindle.yml`. It is the version `@main`
   gave on 2026-12-28, so the risk is low. Check at the next release.

**Seen 2026-12-31 (T1):** the only run so far, 52421073272 of 2026-12-29, failed after 15 minutes because GitHub gave it no
macOS runner. No test ran, so T1 is still open.

## G. Maybe later: Anki decks on GitHub (#68)

- **Decided (user, 2026-12-27):** `.github/workflows/anki_release.yml` is removed for now. It was part of an idea to build
  everything on GitHub, was never tested, and may not be worth it. This closes item C5 / task 4.4 of
  `kamma/archive/20261228_fork_ci_checks/` (GitHub issue https://github.com/sasanarakkha/dpd-db-sbs/issues/63).
- **To get it back:** it is in git; its last version is in commit `f369878aa`:
  `git show f369878aa:.github/workflows/anki_release.yml`

**First decide if it is worth it.** The decks are already built locally with `update_decks.sh`, where they can be checked in
Anki before the upload.

**Known problems to solve first:**
- It called `scripts/work_with_csv/xlsx2csv.py`, which `70b2ce5b7` moved to `scripts/dps_archive/`. Delete both XLSX steps.
- `pat_for_anki.py` needs `../sasanarakkha/study-tools/data/patimokkha_word_by_word.tsv`. The workflow must make it available
  at that path. Without it `sbs_anki_updater.py` now exits with 1 (before the data-loss fixes: an empty Pātimokkha deck).
- `jlumbroso/free-disk-space@main` was not pinned (C6 of the audit).
- It started from the collection in `resources/anki/seed_collection.anki2.tar.gz` (made by
  `scripts/export/sbs_anki_update_seed.py`), last changed on this computer on 2026-07-09. Refresh it first.

**First test:** run it by hand without the two steps that publish (the push to `dpd-pali-courses` and the upload to
study-tools), and compare the note count of each deck with the local collection.

**Kept in the repo, no longer used by a workflow:** `scripts/bash/stage_study_tools.sh`, `scripts/bash/upload_study_tools.sh`,
`scripts/export/for_release.py`, `scripts/export/sbs_anki_update_seed.py`, the `anki_ci` profile in
`scripts/rus_exporter/set_config.py`, and the two archives in `resources/anki/` (34 MB). If the idea is given up, check
each one for other uses, then remove it.
