# Spec: Run our tests on GitHub

- **Issue:** https://github.com/sasanarakkha/dpd-db-sbs/issues/63 (part of #66)
- **Type:** chore. **Plan:** `plan.md` in this folder.
- **Origin:** audit of the fork-local code, 2026-12-25; facts checked again on 2026-12-28 at `b4b860ebb`.

## Overview

No GitHub workflow runs the fork's own tests or the registry check on `sbs-ru`. `typecheck.yml` runs only on pushes to
`main` and on pull requests. The registry check misses some mistakes, and nothing warns before a sync overwrites a
local edit in an unregistered upstream file.

## Request lines

From issue #63:

- **R1:** "A new workflow for pushes to `sbs-ru`: code checks, the registry check, and our tests that need no database"
  - Answer (user, 2026-12-28), to the proposal of ruff rules `E9,F` only: "agree"
- **R2:** "A warning before a sync overwrites a local change in an upstream file that is not in the registry"
- **R3:** "The registry check also finds missing paths, wrong categories and missing sync rules"
- **R4:** "Remove `anki_release.yml`. It cannot finish, because it calls a deleted script, and the decks are built locally."
  Already done in `fe4d7f359`.
- **R5:** "Use a fixed version of the disk cleanup action in our release workflows"

Added while planning:

- **R6**, on the nine failing fork tests: "isnt it relevan here?"
- **R7**, on the files missing in `docs_rus/`: "no there was no intention to miss pictures - it should be fixed on the
  next update-upstream skill run - since it is part of that anyway"
- **R8**, on the queue item and the guide step for R7: "that will be taken care of in this thread right?"
- **R9:** "we need to add actual tests , including github tests"
- **R10:** "the repo only on Mac [...] let's settle problems when they come"

## What it should do

1. **R1, R9, R10** New `.github/workflows/fork_checks.yml` on `macos-latest`, on pushes to `sbs-ru` and by manual start.
   No submodules, database or secrets; read-only permission. Steps: ruff with `E9,F` (syntax errors, undefined and
   unused names) in the pre-commit file scope; `validate_registry.py`; pytest on a named list of fork test files. The
   list includes the test files changed in this thread. The workflow is added to `unique_paths`.
2. **R2** A new Stage 1 step after the fetch lists tracked files that exist in the last accepted upstream commit, differ
   from it in HEAD, and are neither registered nor skipped, each with its last local commit. It only warns and never
   stops the chain. Wording as in the guide: "register them or let them be overwritten".
3. **R3** `validate_registry.py` reports an error for:
   - a path in `unique_paths` or `modified_upstream_files` that does not exist (a glob must match something);
   - an unknown top-level section;
   - an entry without `sync_rule`.

   `temp/anki_decks/` is allowed by name, because it is created at run time. The dead entries
   `exporter/goldendict/templates/sbs_example.html` and `scripts/other/` are removed.
4. **R5** Pin `jlumbroso/free-disk-space` to `cf1e78c50ca91e757bab3edc229027eebfc07871` in `ru_release.yml` and
   `ru_release_kindle.yml`. This is `main` of 2026-11-04, the version used today.
5. **R6** Repair eight failing tests; see the table.
6. **R7, R8** This thread adds the open item to `docs_translation_queue.md` and the test step to the sync guide. The
   next `update-upstream` run copies the files.

| Failing tests | Cause | Repair |
|---|---|---|
| `tests/scripts/export/test_anki_csv.py` (1), `tests/tools/test_tools_for_ru_exporter.py` (1) | Fixed date in the expected text | Patch the date |
| `tests/tools/test_sbs_table_functions.py` (4) | Expected chant data is an old copy of the live files | Small sample files |
| `tests/tools/test_tools_for_ru_exporter.py` (1) | Expects 346 set names, the live file has 353 | Small sample file |
| `tests/test_namespace_isolation.py` (1) | `expected_columns` and `remove_unmatched_rows` lack `_dps` | Rename both |
| `tests/test_dps_docs_parity.py` (1) | Files missing in `docs_rus/` | Next sync (R7) |

## Verified on 2026-12-28

- In a clean clone without database, submodules or upstream remote, the validator and ruff `E9,F` pass.
- 43 fork test files ran in such a clone in 11.5 s: 611 passed, 9 failed. The same 9 fail in the normal checkout.
- Importing `exporter/webapp/main_ru.py` without a database ends the whole pytest run. `test_smoke_infra.py` and
  `test_smoke_test_sync.py` need `config.ini`.
- R2 finds exactly 15 files today, all in `gui2/`, last changed in `318f16b7a`. Upstream merged them as PR #306.
- Every registry entry has a `sync_rule`. The only missing `unique_paths` are the two dead ones and `temp/anki_decks/`.
- 197 files of `docs/` are missing in `docs_rus/`: 195 pictures, `missing_words.pdf`, `robots.txt`. In the queue 114 are
  ticked as done and 83 were never listed. `check_docs_parity.py` compares only `.md` pages. No picture link in the
  Russian pages is broken.

## Assumptions

- After the next sync the R2 list is empty. This can be checked only then.

## Constraints

- `no_sync_files` and `skip_sync_patterns` are not checked for missing paths: they may name upstream files that are
  absent here on purpose.
- `validate_registry_core` is also called by `stage1.py` and `prep_analyzer.py`; both must keep working.

## How we'll know it's done

- One bad-input test for each R3 case fails before the change and passes after it; the real registry passes.
- The R2 step lists the 15 files and Stage 1 continues.
- The eight repaired tests pass.
- After the owner's push, the workflow is green on GitHub.

## What's not included

- The 45 full-rule lint errors in 17 fork files and the 7 unformatted files.
- Copying the missing docs files.
- Real git merges for the sync (C4). The December sync (569 files) replayed as a normal merge gave 31 conflicts: 21 in
  `kamma/` and `conductor/`, 4 submodules, 6 in code or settings. Parked for the five-sync review.
