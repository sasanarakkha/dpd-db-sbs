> **Not approved:** confirm with the user before you start.

# Plan: Copy less code from upstream

Spec: `spec.md` in this folder. Codes such as E2 refer to it.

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

One group per thread. Before each: save the current output as a reference. After: the output is identical, except for
changes named in the thread.

- [x] **6.1 SBS webapp templates (E2).** The trial for the whole idea. Thread: `20261231_sbs_webapp_templates`. The
  template folder is now a list (SBS first, then upstream); no `ChoiceLoader` was needed. 26 of 29 files deleted, 493 of 2,822
  lines (17%). At a sync, 3 files are compared instead of 29. It also repaired an empty "Meaning" cell.
- [ ] **6.2 Path classes (E3, D3).** Remove unused attributes first, then inherit. Look out for `RuPaths` names that also
  exist in `ProjectPaths` with another value.
  → verify: print all paths before and after; only removed names differ.
- [x] **6.3 Help exporters (E5).** → verify: the help entries are identical after #62.
  Done: `kamma/archive/20261231_shared_help_exporter/`. New shared `export_help_dps.py`; 813 lines in the two exporters are now 225
  in three files (non-empty: 633 to 184). All 3 x 1,283 entries equal the baseline.
- [ ] **6.4 DPS GUI classes (E4).** After `20261223_auto_bold_examples` and `20261231_small_fixes`. Stash manager, then database helpers, then test
  dialogs, then the example field. Stop if upstream's class has to be edited.
- [ ] **6.5 Anki rows (E6).** All three functions differ between the two files. Compare both versions of each function and ask the owner which result is right where they
  differ.
- [ ] **6.6** Update `registry.json` and `tests/test_shadow_parity.py` for each converted file.

**Worth doing? Figures from 2026-12-31** (non-empty lines, measured after 6.1):

| Part | Measured | Advice |
| --- | --- | --- |
| 6.3 | RU and SBS help exporters share 285 of about 315 lines; about 190 are also in upstream | Yes, first: largest saving |
| 6.2 | `RuPaths`: 144 names, 52 equal to upstream, 45 with the same name and another value. `DPSPaths`: 103 names, 4 equal. 94 unused in both | Yes: delete unused names and inherit in `RuPaths`; for `DPSPaths` only delete |
| 6.5 | 3 functions, about 90 lines in both files | Yes, small: the gain is one right result, not lines |
| 6.4 | Same as upstream: 30 of 78, 131 of 477, 159 of 533 lines | No, or only the stash manager: most of it is really different |

**Deployment:** a deleted file that the running webapp loads breaks it between `git pull` and the restart.

**Parked:** real git merges for the sync (C4, in `kamma/archive/20261228_fork_ci_checks/spec.md`). Take the figures to the five-sync review. The steps would be: check the
registered upstream files against `8dd95f5c0`, record that commit with `git merge -s ours` on a trial branch, then
compare one normal merge with one normal sync.

## Before finishing

- [ ] Ruff, format, pyright and pyrefly on the touched files; the named tests; the registry validator.
- [ ] **Registry descriptions, in every thread made from this plan.** Compare `local_changes` and `watch_for` in
  `kamma/upstream_sync/registry.json` with the new code and correct them, for each changed file that has a
  description there. Here: `exporter/webapp/sbs_templates/` and
  `exporter/webapp/main_ru.py` (6.1); `tools/paths_ru.py` and `tools/paths_dps.py` (6.2);
  `exporter/goldendict/export_help_ru.py` and `export_help_sbs.py` (6.3); `gui2/dps_example_stash_manager.py`,
  `gui2/dps_test_manager.py`, `gui2/dps_example_field.py` and `gui2/dps_view.py` (6.4).
  Then run `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`. A pass is not enough: the
  validator does not notice an outdated description. Repeat this step after every later change to these files, also
  one the owner asks for while testing.
- [ ] `git status --short` shows only files of this task.
- [ ] Prepare the commit message and stop. The owner commits.
