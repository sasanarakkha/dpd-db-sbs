## Thread
- **ID:** 20261231_small_fixes
- **Objective:** Fix the small faults left over from #61, #62 and the data-loss review.

## Files Changed
- `.github/workflows/fork_checks.yml` — the new test file is in the CI list
- `gui2/dps_example_field.py` — Reload/Last clear old fields for another sentence; OK without a choice does nothing
- `gui2/dps_example_stash_manager.py` — safe write
- `gui2/dps_test_manager.py` — safe write; cut-off rows and damaged exceptions are reported
- `gui2/flet_patch_dps.py`, `gui2/main.py` — a late answer for a removed field no longer freezes the app
- `scripts/bash/rebuild_db.sh`, `scripts/change_in_db/README.md` — empty SBS rows are deleted before the backup
- `scripts/export/dps_anki_updater.py` — lapses are reset
- `scripts/work_with_csv/pat_for_anki.py` — exit code 1 on failure
- `tools/tools_for_ru_exporter.py` — Pāḷi stays Pāḷi in the title and the cells of Russian inflection tables
- `kamma/upstream_sync/registry.json` — descriptions of the changed files
- `tests/` — `test_dps_view`, `test_flet_patch_dps`, `test_rebuild_db`, `test_dps_anki_updater`, `test_pat_for_anki`,
  `test_tools_for_ru_exporter`

## Findings
| # | Severity | Location | What | Fix |
|---|----------|----------|------|-----|
| 1 | minor | `gui2/dps_example_field.py` | A Pass2Add stash with an empty example left the old translation | Fixed, with a test |
| 2 | minor | `gui2/dps_test_manager.py` | A damaged `exceptions` cell became an empty list, and the next save would write it | Fixed, with tests |
| 3 | minor | `kamma/roadmap.md` | Out of date | Fixed |
| 4 | minor | `upstream_text.md` | Commit `d93bc1cbb` is not in the local repo | No fault: it exists on GitHub |
| 5 | nit | `gui2/dps_example_stash_manager.py` | The clean-up after a failed write could raise (also CodeRabbit) | Fixed, with a test |
| 6 | nit | `spec.md` C6 (also CodeRabbit), `upstream_text.md` item 1 | Old or too wide wording | Fixed |
| 7 | nit | `gui2/dps_test_manager.py` | `"123"` as a quoted text would be read as three numbers | Not changed: the app always writes a list |

CodeRabbit, not changed: quoting in `write_tsv` (every cell is quoted, the real file comes back byte for byte); a backup
before the row clean-up (the rows have no content); an empty example keeps a translation typed first (intended, has a
test); one point about the other session's code.

## Fixes Applied
- Findings 1, 2, 3, 5, 6, and the frozen connection from the leftovers. The code fixes were reviewed a second time:
  nothing above nit.

## Test Evidence
- `uv run pytest` on the test files named above (scope: these files, not the full suite) → pass
- The new tests on the old code, in a copy → fail, except those that guard behaviour that must not change
- All 80,294 Russian inflection tables before and after the cell fix → damaged cells 1,059 → 0, the rest unchanged
- The real gui2 app with a hidden browser on a cloned database: Reload, search dialog, "Next Note" to "Save" (4 words;
  for one a dictionary test failed and the script went on as if passed) → pass
- Same app, field removed before its answer → frozen without the patch, answers at once with it
- The running Russian web app for `pañca`, `posa 1.1`, `sandhi 1` → correct
- `delete_empty_sbs_rows.py` on the clone → 2,121 rows deleted, `russian` count unchanged
- ruff, pyright, pyrefly and the registry validator → pass

## Not Verified
- The full test suite (the owner runs it), a real Anki update, a GoldenDict export, the whole rebuild.
- B2 (`.DS_Store`), and C2 in upstream's own code: only a text for upstream exists, not posted.

## Verdict
PASSED
- Review date: 2026-12-31
- Reviewer: independent subagent, model: Opus; also CodeRabbit
- Independence: full (separate context)
