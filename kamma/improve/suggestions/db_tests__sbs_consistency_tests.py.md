# db_tests/sbs_consistency_tests.py

Version: fe1d50722a
Kind: change
Summary: The check before every deck build and every SBS edit takes 1 second instead of 12, and it no longer passes when `sbs_index.csv` cannot be read.
Behaviour: if `sbs_index.csv` cannot be read, the run now fails and says why (until now it passed without a word); five checks that only repeated others are gone, so one fault is reported fewer times. The same rows are found as before.
Live run: run, writes nothing, it only reads dpd.db
Audited by: Claude Opus 5.6, effort max, 2027-01-01

## What it does
Goes through the table `sbs` and looks for examples, sources and translations that are incomplete or
badly written. `scripts/bash/update_decks.sh`, `scripts/cl_dps/dpd-anki` and the skill `/edit-db` start
it before they go on, and stop if it finds a fault. At present it finds none.

## Proposed changes
Speed
1. **The table is loaded once** — until now each of 62 checks loaded all 16,018 rows again.
2. **The DHP check loads only the four columns that it needs** — until now it loaded all headwords with
   everything in them (2.8 seconds of the 12).

Faults
3. **An `sbs_index.csv` that cannot be read counts as a fault** — until now this check then reported
   "0", and the reason was shown nowhere.
4. **The search text can be used** — `example_space_before_fullstop` and
   `example_leading_trailing_whitespace` printed `/\b(123/dhp_example)\b/`, which finds nothing. Now it
   is `/\b(123)\b/`, as in all other checks.
5. **Reminders stand below the result** — the one about the Pātimokkha examples broke the line of its
   own check. Those about DHP examples and issue #47 are now part of the line "solution".

Simpler
6. **Five checks are gone, because others find the same:** `example_space_before_comma`
   (`space_comma_<field>` finds it), `example_capital_letter` (`capital_letter_<field>`),
   `example_missing_bold_open` and `example_missing_bold_close` (`bold_tags_<field>`),
   `example_missing_source` (the checks of example, source and sutta). In 60,000 random rows with such
   faults there was none that only these five had found.
7. **Two rules are written so that one can read them** (`check_pat_consistency`,
   `check_class_anki_consistency`). All 52 combinations of their values give the same result as before.
8. Type hints for `run_one`, the imports at the top, and a marker for the closed issue #20 removed.

## Checks before applying
- `git grep -l -w -e 'check_example_space_before_comma' -e 'check_example_capital_letter' -e 'check_example_missing_bold_open' -e 'check_example_missing_bold_close' -e 'check_example_missing_source' -- ':!kamma'`
  prints only `db_tests/sbs_consistency_tests.py`.
- The same command with `--untracked` prints the same.

## Tests
`tests/test_sbs_consistency.py` and `tests/scripts/cl_dps/test_dpd_anki.py`. The first one is already in
fork_checks.yml. New cases for it:
- Every fault in an example is still found by the whole run. One row for each of the 7 fields in
  `EXAMPLE_FIELDS`, complete and correct (example with `<b>` and `</b>`, source, sutta; for the two
  sbs_example fields also chant and chapter that stand in a small `sbs_index.csv` in `tmp_path`; for
  class_example also `class_anki=3` and a translation): `run_sbs_consistency_tests()` returns 0. The same
  row with one fault returns 1: ` ,` in the example, a capital letter, no `<b>`, no `</b>`, no source.
  All of them the same before and after.
- `check_sbs_index_mapping` with an index file that does not exist, and with one that has no column
  `pali_chant`: today the count is 0 and the whole run returns 0; after the change the count is 1, the
  solution names the error (`FileNotFoundError`, `KeyError`), and the whole run returns 1.
- `check_example_space_before_fullstop` for row 7 with ` .x` in `dhp_example`: the search text is
  `/\b(7/dhp_example)\b/` today and `/\b(7)\b/` after the change.
  `check_example_leading_trailing_whitespace` for a row with a space at the end: the same.
- The whole run with one row that has `pat_source="PAT"`: today the reminder "1 rows still do not have
  Pātimokkha examples" stands between the words "pat consistency" and the result; after the change it
  stands after the result.
- `check_discourses_source_full` with a wrong source: "issue #47" is printed today; after the change it
  stands in the solution and nothing is printed (this changes the present test
  `test_discourses_source_full_logic`).
- `check_dhp_source_consistency`: a headword with a DHP source but without `meaning_1` is not reported.
  Same before and after.
- `check_pat_consistency` and `check_class_anki_consistency`: a table with all combinations of filled and
  empty fields, for `pat_source` also `PAT` and a source without "VIN PAT", for `class_anki` 0, 1, 2 and 3.
  Same before and after.
- How often a whole run reads the table `sbs` (count the SELECT statements with an event of SQLAlchemy):
  more than 50 times today, at most 3 times after the change.

## Live run
`uv run python db_tests/sbs_consistency_tests.py`. About one second. gui2 may stay open. Good result: 58
lines with 0, the reminder about the Pātimokkha examples below the first one, and at the end "All SBS
consistency tests passed."

## Not changing
- `space_comma_edge_<field>` also finds nothing that `space_comma_<field>` does not find, but your plan
  of April 2026 names these three patterns for each field.
- `example_missing_sutta` stays: it alone finds a row that has the source "PAT" and an example, but no
  sutta. At present there is none.
- `check_sbs_example_consistency` writes the same rule twice, for the examples 1 and 2. It is long, but
  easy to read.
- `kamma/edits/guide.md` says that the script takes about 15 seconds. It is only faster now.
