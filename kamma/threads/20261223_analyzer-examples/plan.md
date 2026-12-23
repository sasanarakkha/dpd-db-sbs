# Plan: find examples for missing words with the analyzer

GitHub issue: https://github.com/digitalpalidictionary/dpd-db/issues/250

Read `spec.md` first. Status: proposal, waiting for feedback on the issue.

## Architecture decisions

- **Handover point:** the `matched` file of Pass2Pre, so no new review screen is
  needed.
- **Reuse:** `is_missing_sutta_example` and `is_missing_any_example`
  (`gui2/needs_example.py`), `Pass2PreFileManager`, `Pass2NewWordManager`,
  `collect_all_ids` and `bold_word_in_verse`
  (`exporter/analysis/example_bolding.py`).
- **Selection:** choose passages by missing words instead of analysing whole
  books, to save AI calls.
- **Extraction:** call `find_cst_source_sutta_example(book, ".")` directly.
  `book_to_verses.py` drops passages and stays unchanged.
- **Not abstracted:** `fill_dhp_examples.py` writes SBS fields directly and has
  different rules, so it shares only the bolding helpers.

## Phase 0: Feedback

- [ ] Read the replies on issue #250 and update `spec.md` and this plan.
  → verify: each suggestion is adopted, or listed in `spec.md` with the reason not

## Phase 1: Fix the crash

- [ ] Add a test with a null component `ai_score` to
  `tests/exporter/analysis/test_example_bolding.py`.
  → verify: it fails with the `TypeError`; paste the output here
- [ ] Treat null as 0 in `collect_all_ids`, and fix any lint in that file.
  → verify: `uv run pytest tests/exporter/analysis/test_example_bolding.py tests/exporter/analysis/test_fill_dhp_examples.py tests/scripts/change_in_db/test_fill_dhp_examples.py -v`
  passes, and `collect_all_ids` runs over all 423 verses of `kn2_analysis.json`

## Phase 2: `prepare`

- [ ] Write tests in `tests/exporter/analysis/test_pass2_examples.py`:
  missing-word rules for sutta and commentary books, skipped words, headings,
  full coverage of the target words, unique `num`, part numbering. Then write
  the command.
  → verify: the tests fail before the code exists and pass after
- [ ] Run `uv run python exporter/analysis/pass2_examples.py prepare --book thi --limit 20`.
  → verify: the file has 20 passages, each with a target word, and
  `ai_batch_translate.py --book thi_missing_1 --dry-run` lists all 20

## Phase 3: `load`

- [ ] Write tests: `#4` removed from the source, nested components, headwords
  with examples skipped, rejected headwords skipped, existing entries kept,
  `pass2_auto.json` ids skipped, two headwords with one form reported, new
  words. Then write the command.
  → verify: the tests fail before the code exists and pass after, using
  temporary folders only
- [ ] Add tests that `--dry-run` writes nothing and a second `load` adds nothing.
  → verify: both pass

## Phase 4: Pilot and documentation

- [ ] Run the AI step on the 20 passages, then `load --dry-run`, then `load`.
  Uses AI quota.
  → verify: time, failures and number of queued words are recorded here;
  `matched` entries have the same shape as Pass2Pre's own
- [ ] The editor runs Pass2Auto and Pass2Add on the queued words and marks each
  pick right or wrong.
  → verify: the share of correct picks is recorded here; it decides option B
- [ ] Add the workflow to `exporter/analysis/README.md`, and the new script to
  `unique_paths` in `kamma/upstream_sync/registry.json`.
  → verify: `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`
  passes
- [ ] Run ruff check, ruff format, pyright and pyrefly on each changed Python
  file, then the tests from phases 1 to 3.
  → verify: all pass; `git status --short` shows no stray files
