## Thread
- **ID:** 20261231_fork_cleanup (issues #64, #63, #68)
- **Objective:** remove old archives, unused code and outdated tests, and get the fork tests running on GitHub.

## Files Changed
Range `before-archive-cleanup..2ee3fa7b9`, plus the review fixes below.
- `archive/dps/`, `scripts/dps_archive/` and their tests: deleted, kept at the tag `before-archive-cleanup`
- Anki build on GitHub: six files, three tests and the `anki_ci` profile deleted
- `gui2/dps_test_manager.py`, `gui2/dps_view.py`, `db/backup_tsv/backup_dps.py`, `tabs.js`, SBS `status.html`: unused code removed
- ten state files in `gui2/data`: no longer tracked
- six test files repaired, five deleted; `.github/workflows/fork_checks.yml` runs on Linux
- `tests/test_shadow_cleanup.py`: deletes with `git rm`, where it used to move files to an archive
- guides, `AGENTS.md` and `registry.json`: follow the new rule; study-tools `AGENTS.md`: one sentence (commit `6ba7d298`)

## Findings
| # | Severity | Location | What | Why | Fix |
|---|----------|----------|------|-----|-----|
| 1 | major | `tests/test_shadow_cleanup.py` main | never saw a registered shadow | deleted an original and left its shadow, without a warning | fixed |
| 2 | major | same, `--apply` | deleted upstream files without `as_upstream`; missed users in `.yml`, launchers and short imports | could delete files in use | fixed |
| 3 | minor | same, `git rm` | took a path as a pattern | could delete other files | fixed |
| 4 | minor | `kamma/improve/pipeline.md` | said the validator does not check paths | it does | fixed |
| 5 | minor | `archive_improvements.md`, `guide.md` | old archive rule left in two places | contradicts the new rule | fixed |
| 6 | nit | `tests/test_common_roots_export.py` | comment claimed more than the test proves | misleading | fixed |
| 7 | nit | `plan.md` | no issue link, no note under 5.3 | orientation | fixed |
| 8 | nit | `kamma/roadmap.md` | row 1 still waits for a green run | outdated | row is removed at finalize |
| 9 | nit | `exporter/webapp/specs/state_url_history_management.md` | names `tabs.js` | old spec, nothing loads it | left |

Findings 1 and 2 are older than this thread, but the thread turned "move" into "delete".

## Fixes Applied
- Findings 1 to 7. New tests run the real `--apply` in throwaway repositories; the 8 that target the faults failed on the old script.

## Test Evidence
- GitHub run 52920592719 on `2ee3fa7b9` (scope: all listed fork tests, lint, registry) → pass, 1924 passed, 6 skipped
- 32 affected test files by name, before the first commit → pass, 650 passed, 1 skipped
- 7 affected test files after the review fixes → pass, 151 passed, 1 skipped
- one deliberate break per repaired test file (reviewer) → each test failed as it should
- web app `main_ru` started, six pages read → pass

## Not Verified
- The rewritten part of `tests/test_shadow_cleanup.py` was not read again by an independent reviewer.
- CodeRabbit: not run (rate limit).
- The gui2 window was not opened; only its tests ran.
- The servers were not opened; only their scripts in the repo were read.
- The spec has no request lines (older format).
- 5.6: `git gc` waits until no other session uses the repo. It changes no tracked file.
- 5.10: moved to `kamma/roadmap.md`, next Russian release.

## Verdict
PASSED
- Review date: 2026-12-31
- Reviewer: two independent subagents, models: opus (code, tests, guides) and sonnet (references to deleted files)
- Independence: full (separate context) for the review; the fixes were made and checked by the implementing session
