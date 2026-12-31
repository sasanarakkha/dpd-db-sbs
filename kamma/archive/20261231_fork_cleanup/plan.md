# Plan: Remove old files and unused code

Issues: https://github.com/sasanarakkha/dpd-db-sbs/issues/64, also #63 and #68.

Spec: `spec.md` in this folder. Codes such as D1 refer to it.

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

## Tasks

- [x] **5.1 (D1, D2, decision 2)** Search study-tools, dpd-pali-courses and the server scripts for both paths. Tag the
  commit `before-archive-cleanup`. Delete both folders and the three tests in `tests/scripts/dps_archive/`.
  Update every place that names them: AGENTS.md, `.pre-commit-config.yaml`, `kamma/tech.md`, `guide.md`,
  `archive_improvements.md`, `stage1.py`, `sync_thread_plan.md`, `registry.json`, `scripts/work_with_csv/README.md`,
  `test_shadow_cleanup.py`, `test_upstream_sync_docs_policy.py`.
  New rule: retired files are deleted, and git keeps them.
  Done 2026-12-31. Also changed: `fork_checks.yml`, `conductor/tech-stack.md`, `kamma/improve/pipeline.md`.
  `tests/test_shadow_cleanup.py --apply` now runs `git rm` and refuses untracked or changed files. 38 untracked HTML
  copies in `archive/dps` were removed too: their text is in git history. The servers do not use the folders.
  → verify: no live file names either folder, and the two test files pass. The checkout is 91 MB smaller; `.git` is not.
- [x] **5.2 (D4)** Remove the unused code, `git_commit_dps()` included. Search by name first, including templates and `getattr`.
  Done 2026-12-31. The SBS `bold_definitions.html` is in use and stays. `subprocess` is now in the list of intended
  differences for `backup_dps.py` in `tests/test_shadow_parity.py`.
- [x] **5.3 (D5)** `git rm --cached` the ten state files, after the owner confirms that no second computer gets them
  through git.
  Done 2026-12-31. "There is no second computer." The files stay on disk; their registry entries are removed.
- [x] **5.6 (D6)** Owner, on this computer: delete the log, look through `temp/` **after #60**, then `git gc` with no
  other session running.
  2026-12-31: log deleted. `temp/` listed: about 7 MB is used by nothing, the rest belongs to scripts. `git gc` waits: two
  other sessions were open in this repo. Owner, 2026-12-31: "agree" to leaving `temp/` as it is and running `git gc`
  without the agent; moved to the small steps in `kamma/roadmap.md`.
- [x] **5.7 (T2)** Find why each of the six test files fails, then repair or remove it.
  → verify: each passes by name, or is deleted with the owner's approval.
  Done 2026-12-31. All were outdated tests, no fault in the code. Five repaired; `test_readme_standards` deleted.
- [x] **5.8 (T3)** The same for the five test files that import missing code. → verify: as in 5.7.
  Done 2026-12-31. `test_tpr_exporter_ru` repaired (the function was renamed); the other four tested archived tools and
  are deleted.
- [x] **5.9 (T1)** Owner: push, or start the workflow again. → verify: the run on `sbs-ru` is green. If GitHub again gives no
  macOS runner, ask the owner whether to use another runner.
  Run 52917592842 of 2026-12-31 got no macOS runner either. Owner: "do gittests on linux always". Switched to
  `ubuntu-latest`.
  First Linux run (52920318467): the registry named the ten files of 5.3. Entries removed; the check on this computer
  could not see it, because the files are still on disk.
  Run 52920592719 on commit `2ee3fa7b9` is green: 1924 passed, 6 skipped.
- [x] **5.10 (T4)** At the next release: → verify: the disk cleanup step is green.
  Moved to the small steps in `kamma/roadmap.md`, 2026-12-31 (owner).
- [x] **5.11 (G)** Owner decides: give up the Anki build on GitHub, or keep it for later? If it is given up, check each file
  listed under G for other uses, then remove it.
  Done 2026-12-31: given up. The six files, the `anki_ci` profile and their three tests are removed. The matching
  sentence in study-tools `AGENTS.md` is removed too (separate repo, separate commit).

## Before finishing

- [x] Ruff, format, pyright and pyrefly on the touched files; the named tests; the registry validator.
- [x] **Registry descriptions.** Compare `local_changes` and `watch_for` in
  `kamma/upstream_sync/registry.json` with the new code and correct them, for each changed file that has a
  description there. Here: `AGENTS.md` and `.pre-commit-config.yaml` (5.1),
  `gui2/dps_test_manager.py`, `gui2/dps_view.py` and `exporter/webapp/sbs_templates/` (5.2),
  `db/backup_tsv/backup_dps.py` if `git_commit_dps()` is removed, and `.gitignore` if 5.3 changes it.
  Then run `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`. A pass is not enough: the
  validator does not notice an outdated description. Repeat this step after every later change to these files, also
  one the owner asks for while testing.
- [x] `git status --short` shows only files of this task.
- [x] Prepare the commit message. The owner approved the commit on 2026-12-31.

## Leftovers

Answered 2026-12-31 (owner: "yes" to all three suggestions).

- `.github/workflows/fork_checks.yml`: the six repaired test files were not in its list. Added; they pass in a clean copy
  without database and `config.ini`.
- `gui2/dps_test_manager.py`: `run_tests` was also used by nothing. Removed.
- `conductor/docs/documentation_standards.md` and `conductor/templates/DIR_README_TEMPLATE.md`: nothing checks them now.
  Left as they are.
- `tests/test_shadow_cleanup.py --apply` (found in the review, fixed): it never saw a registered shadow, deleted upstream
  files if `as_upstream` was missing, and overlooked users in `.yml` files, launchers and imports of short names.
- `exporter/webapp/specs/state_url_history_management.md` still names `tabs.js`. An old spec; left as it is.
- The rewritten part of `tests/test_shadow_cleanup.py` had no second reviewer, and CodeRabbit did not run (rate limit).
  Accepted untested: "agree".
