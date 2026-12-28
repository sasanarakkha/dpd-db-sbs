# Plan: DPS tab: lost and wrong data

Spec: `spec.md` in this folder. Codes such as B1 refer to it. Status: ready for `/kamma:2-do`.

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

All tests go in `tests/gui2/test_dps_view.py` unless named.

- [ ] **2.1 Extra fields (B1, decision 1).** One shared prefix list, imported by view and preview, so they cannot differ.
  Test: every `ALL_DPS` field that exists in the SBS or Russian table is either saved or on a named read-only list.
- [ ] **2.2 Stash (B2).** Pass `DPSPaths().example_stash_json_path` in `dps_fields.py`. Test: a Pass2Add save does not
  change a DPS stash.
- [ ] **2.3 Tests that cannot load (B3).** `load_tests()` reports the error and the run fails with a clear message. No
  tests also counts as a failure. `add_exception()` returns the real result of saving.
- [ ] **2.4 Class translations (B4, decision 4).** Use the same sentence as the condition, and show the number of rows in
  the preview.
- [ ] **2.5 Empty rows and the "Next Note" filter (B5, B6, decision 5).** Create an SBS or Russian row only when a field has a
  value. The filter accepts `sbs_index` only when it is neither `None`, `""` nor 0, in the query and in the Python check.
  Leave the stored values of the three number columns as they are. Test: a word whose `sbs_index` is `""`, with no other
  match, is neither returned nor counted.
- [ ] **2.6 Old data (B5).** A one-time script with `--dry-run`, run by the owner after a backup: remove the 2,121 empty SBS
  rows. The TSV files change, so commit them separately.
- [ ] **2.7 [R] items (B7, B8, B9).** Confirm first. Then: remember the ID with the comment, make `dps_id` read-only, reset
  `tests_passed` on every edit, bring over the three upstream fixes.
  → verify: the named tests, then the DPS tab at full and half width.

## Before finishing

- [ ] Ruff, format, pyright and pyrefly on the touched files; the named tests; the registry validator.
- [ ] `git status --short` shows only files of this task.
- [ ] Prepare the commit message and stop. The owner commits.
