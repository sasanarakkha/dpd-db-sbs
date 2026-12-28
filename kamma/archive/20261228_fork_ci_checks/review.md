## Thread
- **ID:** 20261228_fork_ci_checks
- **Issue:** https://github.com/sasanarakkha/dpd-db-sbs/issues/63
- **Objective:** Run the fork's code checks, registry check and database-free tests on GitHub; make the registry check
  stricter; warn before a sync overwrites unregistered local edits.

## Files Changed
- `.github/workflows/fork_checks.yml` — new workflow: ruff `E9,F`, registry check, 129 named test files
- `.github/workflows/ru_release.yml`, `ru_release_kindle.yml` — `free-disk-space` pinned to a commit
- `kamma/upstream_sync/scripts/validate_registry.py` — missing paths, unknown sections, missing `sync_rule`
- `kamma/upstream_sync/scripts/prep_analyzer.py`, `stage1.py` — overwrite warning step
- `kamma/upstream_sync/registry.json`, `guide.md`, `docs_translation_queue.md` — entries and descriptions
- `scripts/build/db_rebuild_from_tsv_dps.py` — two functions renamed with `_dps`
- `tests/conftest.py` — new: clears `FORCE_COLOR` for all tests
- `kamma/tech.md` — line about the new workflow
- Six test files and two fixture files — new tests, eight repaired tests
- `kamma/drafts/5_*/spec.md`, `kamma/drafts/7_*/plan.md` — links to the moved thread folder

## Findings
| # | Severity | Location | What | Why | Fix |
|---|----------|----------|------|-----|-----|
| 1 | nit | `prep_analyzer.py` `_is_registered_local`, `_is_collision` | Ignore `*` in registered paths (CodeRabbit found the first) | A file registered by pattern would be listed in the warning; a new upstream file could clash unseen | Fixed: matches patterns with `fnmatch` |
| 2 | nit | four listed tests | Fail if `FORCE_COLOR` is set | A local run can fail for no real reason | Fixed: `tests/conftest.py` clears it |
| 3 | nit | `kamma/tech.md` | No line about the new workflow | Project notes are incomplete | Fixed: line added |

No blocking, major or minor findings.

## Fixes Applied
- All three findings, at the user's request. The two pattern tests in `tests/test_prep_analyzer.py` and the four colour
  tests failed before the fixes and pass after them.

## Test Evidence
- Workflow commands (scope: all three steps, 129 test files, in a fresh shallow clone with these changes; empty HOME,
  bare PATH with `uv` and `node`, `CI` and `GITHUB_ACTIONS` set) → pass; 1822 passed, 6 skipped. Repeated after the
  fixes, without and with `FORCE_COLOR=0`: same result
- Bad input in a second clone: undefined name → ruff exit 1; wrong registry path → validator exit 1
- The 10 affected test files in the normal checkout → pass
- ruff check, ruff format, pyright, pyrefly (scope: each of the 11 changed Python files; the three touched by the fixes
  again after them) → pass
- Overwrite warning on the real repo → the expected 15 `gui2` files
- Pinned commit is the current `main` of `free-disk-space`; 197 missing docs files counted again
- CodeRabbit (scope: all uncommitted files) → 1 finding, number 1 above

## Not Verified
- R1, R9 partly met: the workflow has not run on GitHub's own runner. The owner pushes, then checks that it is green.
- R5: the release workflows were not run with the pinned action; it is the same version `@main` gives today.
- R7: the docs files are copied in the next `update-upstream` run, as the user decided.
- R2: Stage 1 as a whole was not run, only its new function on the real repo and its step tests.
- 40 of the 169 fork test files are not in the workflow; reasons in `plan.md` 5.1. The reasons were not rechecked.
- 6 skipped tests: 4 need `dpd.db`, 2 need files that are absent in a clean clone.

## Verdict
PASSED
- Review date: 2026-12-28
- Reviewer: Claude Code, fresh session, plus CodeRabbit; model: claude-opus-5-6
- Independence: full (separate context) for the review; the three small fixes were made and checked by the reviewer
