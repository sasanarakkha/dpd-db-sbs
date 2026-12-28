# Plan: Run our tests on GitHub

Spec: `spec.md` in this folder. Codes such as C1 refer to it. Status: draft, not approved.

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

Do the five fixes in `kamma/threads/20261225_sync_audit_fixes` first or together. They touch the same files.

- [ ] **4.1 (C3)** New `.github/workflows/fork_checks.yml` on pushes to `sbs-ru`: ruff, the registry validator and a named
  list of fork tests that need no database. Register it in `unique_paths`.
  → verify: a branch with a wrong registry path fails; the clean branch passes.
- [ ] **4.2 (C1)** Stage 1 lists upstream files that differ from the last accepted commit and are not registered, with the
  last commit that changed them. Warning only.
  → verify: at the current commit it lists the 15 `gui2` files of PR #306. After the next sync it lists none.
- [ ] **4.3 (C2)** `validate_registry.py` fails on a missing path, an unknown category and a missing `sync_rule`. Allow
  runtime paths such as `temp/anki_decks/` by name. Remove the dead entries.
  → verify: one bad-input test for each case, and the real registry passes.
- [x] **4.4 (C5, decision 3)** Done 2026-12-27: removed; see `kamma/drafts/5_20261227_release_and_rebuild_fixes/`. Was: Remove `anki_release.yml` and its registry entry. If you keep it: remove the two XLSX steps
  and check out study-tools so that `pat_for_anki.py` finds its file.
- [ ] **4.5 (C6)** Pin `free-disk-space` to a commit in the fork's workflows.

## Before finishing

- [ ] Ruff, format, pyright and pyrefly on the touched files; the named tests; the registry validator.
- [ ] **Registry descriptions.** Compare `local_changes` and `watch_for` in
  `kamma/upstream_sync/registry.json` with the new code and correct them, for each changed file that has a
  description there. Here: `.github/workflows/ru_release.yml` and
  `.github/workflows/ru_release_kindle.yml` (4.5).
  Then run `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`. A pass is not enough: the
  validator does not notice an outdated description. Repeat this step after every later change to these files, also
  one the owner asks for while testing.
- [ ] `git status --short` shows only files of this task.
- [ ] Prepare the commit message and stop. The owner commits.
