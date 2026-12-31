> **Not approved:** confirm with the user before you start.

# Plan: Remove old files and unused code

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

- [ ] **5.1 (D1, D2, decision 2)** Search study-tools, dpd-pali-courses and the server scripts for both paths. Tag the
  commit `before-archive-cleanup`. Delete both folders and the three tests in `tests/scripts/dps_archive/`.
  Update every place that names them: AGENTS.md, `.pre-commit-config.yaml`, `kamma/tech.md`, `guide.md`,
  `archive_improvements.md`, `stage1.py`, `sync_thread_plan.md`, `registry.json`, `scripts/work_with_csv/README.md`,
  `test_shadow_cleanup.py`, `test_upstream_sync_docs_policy.py`.
  New rule: retired files are deleted, and git keeps them.
  → verify: no live file names either folder, and the two test files pass. The checkout is 91 MB smaller; `.git` is not.
- [ ] **5.2 (D4)** Remove the unused code, `git_commit_dps()` included. Search by name first, including templates and `getattr`.
- [ ] **5.3 (D5)** `git rm --cached` the ten state files, after the owner confirms that no second computer gets them
  through git.
- [ ] **5.6 (D6)** Owner, on this computer: delete the log, look through `temp/` **after #60**, then `git gc` with no
  other session running.
- [ ] **5.7 (T2)** Find why each of the six test files fails, then repair or remove it.
  → verify: each passes by name, or is deleted with the owner's approval.
- [ ] **5.8 (T3)** The same for the five test files that import missing code. → verify: as in 5.7.
- [ ] **5.9 (T1)** Owner: push, or start the workflow again. → verify: the run on `sbs-ru` is green. If GitHub again gives no
  macOS runner, ask the owner whether to use another runner.
- [ ] **5.10 (T4)** At the next release: → verify: the disk cleanup step is green.
- [ ] **5.11 (G)** Owner decides: give up the Anki build on GitHub, or keep it for later? If it is given up, check each file
  listed under G for other uses, then remove it.

## Before finishing

- [ ] Ruff, format, pyright and pyrefly on the touched files; the named tests; the registry validator.
- [ ] **Registry descriptions.** Compare `local_changes` and `watch_for` in
  `kamma/upstream_sync/registry.json` with the new code and correct them, for each changed file that has a
  description there. Here: `AGENTS.md` and `.pre-commit-config.yaml` (5.1),
  `gui2/dps_test_manager.py`, `gui2/dps_view.py` and `exporter/webapp/sbs_templates/` (5.2),
  `db/backup_tsv/backup_dps.py` if `git_commit_dps()` is removed, and `.gitignore` if 5.3 changes it.
  Then run `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`. A pass is not enough: the
  validator does not notice an outdated description. Repeat this step after every later change to these files, also
  one the owner asks for while testing.
- [ ] `git status --short` shows only files of this task.
- [ ] Prepare the commit message and stop. The owner commits.
