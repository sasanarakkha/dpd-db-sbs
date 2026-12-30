## Thread
- **ID:** 20261230_edit_db_skill
- **Objective:** a skill `/edit-db` that tests, shows, writes and records one approved correction of a headword, Russian or SBS row.

## Files Changed
- `scripts/change_in_db/apply_approved_edit.py`, `tests/scripts/change_in_db/test_apply_approved_edit.py` — check, write, except; tests
- `gui2/dps_test_manager.py`, `tests/gui2/test_dps_view.py` — an exception reaches every DPS test of the same name
- `kamma/edits/guide.md`, `improvements.md`, `test_exceptions.tsv`, `kamma/audit/decisions.md`, `.claude/commands/edit-db.md` — the skill
- `AGENTS.md`, `kamma/workflow.md`, `.gitignore`, `kamma/upstream_sync/registry.json`, `scripts/change_in_db/README.md`, `.github/workflows/fork_checks.yml` — pointers, ignored files, descriptions, CI
- `gui2/data/corrections_deva.json` — first real edit (1389)
- `../dpd-pali-courses/kamma/edits/common.md` — three sentences; own commit there

## Findings
| # | Severity | Location | What | Why | Fix |
|---|----------|----------|------|-----|-----|
| 1 | minor | script, `add_exception` | a new line was glued to a last line without an end | exception lost, success reported | line end added first |
| 2 | minor | guide, SBS edits | did not say that `gui2` must be closed | an open DPS tab writes old values back | added to step 3 |
| 3 | minor | guide, step 1 | a waiting correction was not shown, its stop not explained | agent stuck at that stop | command and rule added |
| 4 | minor | guide, step 4 | no way back described after "wrong after the write" | data is written already | rule added |
| 5 | minor | script, `load_edit` | stray spaces accepted | `gui2` removes them, tests miss them | refused |
| 6 | minor | script, `load_edit` | id `7.9` or `true` was taken as 7 or 1 (CodeRabbit); a list as `table` gave a traceback | wrong headword | only whole numbers, clean stop |
| 7 | nit | tests | nine behaviours without a test | | the main ones covered |

CodeRabbit, not valid: "file errors may not reach the script" (`_save_dict` does not catch them, `update_corrections` raises them
again); "waiting values may hide a failure" (the tests run on the row with these values on purpose, as in `gui2`, see `spec.md`).

## Fixes Applied
- All seven findings; before the review, the open leftovers (`plan.md` → Leftovers).

## Test Evidence
- `uv run pytest` on the new test file, `test_dps_view.py`, `test_corrections_manager.py`, `test_apply_all_corrections.py`, `test_db_tests_manager.py` (affected files, not the full suite) → 145 passed
- Script broken in 8 ways, one at a time → 7 caught; the 8th (no `rollback`) changes nothing, because closing the session rolls back too
- ruff, ruff format, pyright, pyrefly on the four Python files → pass; `validate_registry.py` → pass
- `check` on a temporary database, by the reviewer: about 1.7% of headwords and Russian rows, 4% of SBS rows → no crash
- `db_tests/sbs_consistency_tests.py` (whole SBS table) → pass
- Two real edits (65126 Russian, 1389 headword) written and read back; the owner saw both in `gui2`

## Not Verified
- Full test suite (the owner runs it) and the CI run.
- A real SBS write: only checks and dry runs, as the spec planned.
- R10: the OpenBot prompt was given in the chat; its read-only commands were run, the push was not.
- `scripts/cl_dps/dpd-upstream-push-corrections` was read, not run.
- All other request lines are met.

## Verdict
PASSED
- Review date: 2026-12-30
- Reviewer: independent subagent, model: Opus; plus CodeRabbit. The fixes after the review were checked by the implementer only.
- Independence: full (separate context)
