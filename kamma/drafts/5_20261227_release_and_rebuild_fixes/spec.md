# Spec: Small fixes found in the data-loss review

- **Status:** draft, not approved. Only the removal of the workflow (item 1) is done.
- **Issue:** https://github.com/sasanarakkha/dpd-db-sbs/issues/68
- **Origin:** review of `20261226_fork_data_loss` on 2026-12-27 (`review.md` there). All three faults are older than that thread.
- **To start:** move this folder to `kamma/threads/` after approval and write `plan.md`.

## 1. Maybe later: build the Anki decks on GitHub

- **Decided (user, 2026-12-27):** `.github/workflows/anki_release.yml` is removed for now. It was part of an idea to build
  everything on GitHub, was never tested, and may not be worth it. This closes item C5 / task 4.4 of
  `kamma/drafts/3_20261227_fork_ci_checks/` (GitHub issue https://github.com/sasanarakkha/dpd-db-sbs/issues/63).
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

## 2. `pat_for_anki.py` reports success when it fails

- `process_patimokkha_csv()` in `scripts/work_with_csv/pat_for_anki.py` prints a red message and returns if the source TSV
  is missing or unreadable, or if the CSV cannot be written. The script still exits with 0.
- `update_decks.sh` has `|| exit 1` after it, which therefore never triggers. The update goes on with the older CSV. No notes
  are lost, but the deck is out of date.

**Fix:** return `False` in these three cases and exit with 1, as `sbs_anki_updater.py` does.

**Done when:** a new test for each of the three cases fails before the fix and passes after it, and the existing tests in
`tests/scripts/work_with_csv/test_pat_for_anki.py` still pass.

## 3. A `.DS_Store` file stops the rebuild halfway

- `get_sc_file_list()` in `db/variants/extract_variants_from_sc.py` takes every file under
  `resources/sc-data/sc_bilara_data/variant/pli/ms` and reads it as JSON. macOS Finder creates `.DS_Store` files there; two
  existed on 2026-12-27 (in `ms/` and `ms/sutta/`), none on 2026-12-28.
- `rebuild_db.sh` then stops after the database was dropped. The TSV files are not harmed.

**By hand, before a rebuild:** look for these files again and delete them. Finder can create them at any time.

**Lasting fix:** `rglob("*.json")` instead of `rglob("*")`. The file is upstream's and the same there, so propose it upstream
instead of changing it only in the fork.

**Done when:** with a `.DS_Store` file in a test folder, the function returns only the JSON files.

## Not included

- The failing test in `tests/test_common_roots_anki_test_field.py` (`TypeError` in `scripts/export/anki_csv.py`). Its cause
  was not investigated.

## Step to include in `plan.md`

- [ ] **Registry descriptions.** Compare `local_changes` and `watch_for` in
  `kamma/upstream_sync/registry.json` with the new code and correct them, for each changed file that has a
  description there. On 2026-12-28 no file named for a fix here has one, so
  this applies only if the work touches another file.
  Then run `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`. A pass is not enough: the
  validator does not notice an outdated description. Repeat this step after every later change to these files, also
  one the owner asks for while testing.
