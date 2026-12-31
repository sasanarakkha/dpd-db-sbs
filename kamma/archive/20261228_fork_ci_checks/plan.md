# Plan: Run our tests on GitHub

Issue: https://github.com/sasanarakkha/dpd-db-sbs/issues/63. Spec: `spec.md` in this folder.

## Architecture Decisions

- Ruff on GitHub uses only `E9,F`; the pre-commit hook keeps the full rules for touched files.
- The workflow runs on `macos-latest`, the only platform the fork is used on.
- The test list stands in the workflow itself, by file name. No new marker or list file.
- The overwrite warning is a new Stage 1 step. It never fails the chain and does not change the manifest.
- Missing docs files are handed to the next sync, not copied here.

## Working rules

- Never the full test suite; name the files, one pytest run at a time. Never test on the live `dpd.db`.
- Every touched Python file passes `ruff check`, `ruff format`, `pyright` (`--project /dev/null` for `tests/`) and
  `pyrefly`.
- Do not touch `resources/` or other threads. No commit or push without the owner.

## Model Strategy

| Phase | Tier | Suggested model | Reason |
|---|---|---|---|
| Planning | Pro | Opus | done |
| 1–5 | Fast | Sonnet | small, fully specified edits |
| Review (`/kamma:3-review`) | Pro | Opus | the sync scripts are shared |

## Phase 1 — Repair the eight tests (R6) — *Fast*

- [x] 1.1 Fix the date in `test_get_feedback` (patch `anki_csv.current_date_year`) and in
  `test_make_ru_meaning_raw_only` (patch `year_month_day_dash`, as the same file does near line 222).
  → verify: `uv run pytest tests/scripts/export/test_anki_csv.py -v` passes, and the raw-only test passes.
- [x] 1.2 Let the four failing chant tests in `tests/tools/test_sbs_table_functions.py` and `test_read_set_ru_from_tsv` in
  `tests/tools/test_tools_for_ru_exporter.py` read small sample files in `tmp_path`, with exact expected values. Clear
  any cache in `tools/sbs_table_functions.py` before and after each test.
  → verify: both files pass; changing one sample value makes the matching test fail.
- [x] 1.3 In `scripts/build/db_rebuild_from_tsv_dps.py` rename `expected_columns` and `remove_unmatched_rows` to
  `expected_columns_dps` and `remove_unmatched_rows_dps`. Search the whole repo for the old names, `registry.json` too.
  → verify: `uv run pytest tests/test_namespace_isolation.py tests/scripts/build/test_db_rebuild_from_tsv_dps.py -v`
  passes; the search finds no old name.

## Phase 2 — Stricter registry check (R3) — *Fast*

- [x] 2.1 Write failing tests in `tests/test_validate_registry.py`: missing path in `unique_paths`; missing path in
  `modified_upstream_files`; glob without a match; unknown section; missing `sync_rule`. Also one test that
  `temp/anki_decks/` is allowed.
  → verify: the five bad-input tests fail; paste the output here.
  Output: `5 failed, 32 passed`: missing_unique_path, missing_modified_upstream_path, unique_path_glob_without_match,
  unknown_top_level_section, entry_without_sync_rule. Four older upstream-ref tests then needed `db/models.py` in
  their temporary repo (setup only, assertions unchanged).
- [x] 2.2 Implement the checks in `validate_registry.py`. Path checks run only when `repo_root` is given.
  → verify: `uv run pytest tests/test_validate_registry.py tests/test_stage1.py tests/test_prep_analyzer.py
  tests/test_sync_schema.py -v` passes.
- [x] 2.3 Remove `exporter/goldendict/templates/sbs_example.html` and `scripts/other/` from `unique_paths`.
  → verify: the validator names exactly these two before the removal and passes after it.

## Phase 3 — Overwrite warning in Stage 1 (R2) — *Fast*

- [x] 3.1 Test first in `tests/test_prep_analyzer.py`, then add to `prep_analyzer.py` a function that lists files modified
  between `last_accepted_upstream_sha` and HEAD (`git diff --name-status -z --no-renames --diff-filter=M
  --ignore-submodules`), without registered and skipped paths, each with its last local commit.
  → verify: the tests cover an unregistered, a registered and a skipped file; on the real repo the function lists the
  15 `gui2` files.
- [x] 3.2 Add the step to `stage1.py` after "git fetch upstream"; it always succeeds. Update the step-order test, the word
  "six" in `stage1.py`, and `kamma/upstream_sync/guide.md` § Stage 1.
  → verify: `uv run pytest tests/test_stage1.py tests/test_upstream_sync_docs_policy.py -v` passes, with a new test that
  the chain continues after a warning.

## Phase 4 — Hand the missing docs files to the next sync (R7, R8) — *Fast*

- [x] 4.1 In `kamma/upstream_sync/docs_translation_queue.md` § Pending add one open item: copy the 197 non-page files that
  `docs_rus/` lacks (195 pictures, `missing_words.pdf`, `robots.txt`), and allow the local page
  `technical/generate_pli2ru_json.md` in the parity test, as `check_docs_parity.py` already does.
  → verify: the item is unticked under Pending; `uv run pytest tests/test_prep_analyzer.py -v` passes.
- [x] 4.2 In the docs check step of `kamma/upstream_sync/guide.md` add: also run
  `uv run pytest tests/test_dps_docs_parity.py -v`, because `check_docs_parity.py` sees only `.md` pages. Once it passes,
  add it to `fork_checks.yml`.
  → verify: `uv run pytest tests/test_upstream_sync_docs_policy.py -v` passes.

## Phase 5 — The GitHub workflow (R1, R5, R9) — *Fast*

- [x] 5.1 In a clean clone in the scratchpad, with its own `uv sync --all-groups` and an empty HOME, run the test files that
  only the fork has (169 on 2026-12-28), by name and in batches. Keep those that pass without database, `config.ini` or
  submodules. Leave out `tests/scripts/dps_archive/` and `tests/test_dps_docs_parity.py`.
  → verify: each left-out file stands here with its reason.
  Done: 169 fork-only test files, 129 kept, 40 left out. In a fresh shallow clone the 129 give
  `1822 passed, 6 skipped`, exit 0. Left out:
  - `tests/scripts/dps_archive/` (3) and `test_dps_docs_parity.py` (1): by this task.
  - Need `dpd.db` (19): `test_bd_search_sbs`, `test_ai_generate_remove_irrelevant`,
    `test_ai_generate_translation`, `test_ai_generate_translation_rejects`, `test_ai_meaning_checker`,
    `test_batch_runner_status`, `test_model_benchmark`, `test_class_relation`, `test_copy_examples`,
    `scripts/change_in_db/test_vib_rule_workflow`, `test_fill_dhp_examples`, `test_vib_rule_workflow`,
    `test_dps_exporters_functional`, `test_dps_webapp_observability`, `test_tamil_translation`,
    `test_kindle_exporter_ru`, `test_sbs_anki_deck_config`, `test_analyzer_lookup`, `test_grammar_struct`.
  - Need `dpd.db` or the Anki collection (2): `test_dps_imports` (only `main_ru`), `test_sbs_anki_exporter`.
  - Need `config.ini` (3): `test_smoke_infra`, `test_smoke_test_sync`, `test_tpr_download_index`.
  - Need the git-ignored `.opencode/` (1): `test_pipeline_improvement_smoke`.
  - PRE-EXISTING — NOT CAUSED BY THIS THREAD, fail in the normal checkout too (6): `test_move_decks`,
    `test_common_roots_anki_test_field`, `test_common_roots_export`, `test_dps_logic`,
    `test_readme_standards`, `test_ask`.
  - PRE-EXISTING, import code that does not exist (5): `test_check_readmes`, `test_generate_draft`,
    `test_list_dirs`, `test_model_eval`, `test_tpr_exporter_ru`.
- [x] 5.2 Create `.github/workflows/fork_checks.yml`: `macos-latest`, push to `sbs-ru` and `workflow_dispatch`,
  `contents: read`, Python 3.13, no submodules; steps ruff `E9,F`, validator, pytest with the list from 5.1, which must
  include the test files of phases 1–3. Add the workflow to `unique_paths`.
  → verify: each command passes in a fresh clean clone with these changes; there, a wrong registry path, an undefined
  name and a broken test each give a non-zero exit.
  Done: all three gave exit 1. The ruff step also excludes `scripts/dps_archive/`, as the pre-commit hook
  does. Not verified: the run on GitHub's own runner.
- [x] 5.3 Pin `free-disk-space` to `cf1e78c50ca91e757bab3edc229027eebfc07871` in `ru_release.yml` and
  `ru_release_kindle.yml`.
  → verify: a search finds no `free-disk-space@main` in `.github/`.

## Before finishing — *Fast*

- [x] **Registry descriptions.** Compare `local_changes` and `watch_for` in `kamma/upstream_sync/registry.json` with the new
  code, for `ru_release.yml`, `ru_release_kindle.yml` and `scripts/build/db_rebuild_from_tsv_dps.py`, and correct them.
  Then run `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`. A pass is not enough: it does not notice
  an outdated description. Repeat after every later change to these files.
- [x] Lint, format and type checks on the touched files; the tests named above; `git status --short` shows only files of
  this task.
- [ ] Prepare the commit message (`ref #63`) and stop. After the owner's push, check that the workflow run is green.

## Leftovers

New thread = `kamma/threads/20261228_fork_ci_checks_leftovers/`, merged on 2026-12-31 into
`kamma/threads/20261231_fork_cleanup/` (items 1-4) and `kamma/threads/20261228_sync_audit_fixes_leftovers/` (item 5).

- 45 full-rule lint errors in 17 fork files and 7 unformatted files. **Dropped:** each is fixed when the file is next edited.
- Real git merges for the sync (C4 in `spec.md`). **Done:** parked in `kamma/threads/20261231_copy_less_upstream/plan.md`.
- Missing docs files (R7). **Done:** open item in `kamma/upstream_sync/docs_translation_queue.md`.
- Issue #63 links to the old draft folder. **Done:** the finalize comment gives the new location.
- 6 failing and 5 broken fork test files. **Saved:** new thread, items 2 and 3.
- Other left-out test files (needs under 5.1); reasons not rechecked. **Dropped:** the workflow runs only tests that need no database or local files.
- A new fork test file must be added to `fork_checks.yml` by hand. **Done:** rule in `AGENTS.md`, "Corrections To The Upstream Rules Above".
- `validate_registry.py` fails on an upstream rename until the pull. **Dropped:** the failure is correct and ends with the pull.
- `tests/test_sbs_anki_exporter.py` was run once against the live `dpd.db`. **Dropped:** `dpd.db` was not written.
- Workflow not yet run on GitHub. **Saved:** new thread, item 1.
- Release workflows not run with the pinned action. **Saved:** new thread, item 4.
- Stage 1 not run as a whole; the warning should be empty after the next sync. **Saved:** new thread, item 5.
- Commit message. **Done:** given to the owner at finalize.
