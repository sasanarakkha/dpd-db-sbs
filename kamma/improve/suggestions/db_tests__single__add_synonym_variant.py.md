# db_tests/single/add_synonym_variant.py

Version: e1bb2b296c
Kind: archive
Summary: The old synonym script, which upstream deleted in April 2026 and replaced with newer ones; if you started it today, it would save variants in a column that nothing reads any more.
Audited by: Claude Opus 5.6, effort max, 2027-01-01

## What it does
Looks for words with the same meanings and asks whether they are synonyms or variants of each other.
The newer scripts beside it do the same with better rules: `just add-synonyms-single`,
`just add-synonyms-multi`, and `just add-synonyms-del` to take wrong ones back.

## Proposed changes
- Delete `db_tests/single/add_synonym_variant.py`.
- Keep `db_tests/single/add_synonym_variant.json`: in spite of its name it belongs to
  `add_synonym_variant_multi.py`, which reads and writes it (`syn_var_exceptions_path` in
  `tools/paths.py`).
- No other line has to go: the script has no test, no entry of its own in `registry.json` (the entry
  `db_tests/` for the whole folder stays) and no line in `fork_checks.yml` or in the `justfile`.

The evidence:
- Upstream deleted it in its commit 17aca30c0 (2026-04-27, "archive old synonym and variant code").
  Here it was left over: our last change to it is the sync of 2026-04-08, before that commit.
- Nothing imports it, starts it or names it.
- It does not fit the database any more. The answer "v" writes into the column `variant`, which has been
  empty since 2026-07-25 and is marked for deletion in `db/models.py`. Today variants stand in
  `var_phonetic` (10,684 words) and `var_text` (3,223 words). The script knows neither of them, so the
  answer "s" could also make a synonym of a word that is already recorded as a variant.
- The answer "e" would rewrite the list of exceptions of the newer script, all in one line and with
  `\u` codes instead of the Pāḷi letters.

## Checks before applying
- `git grep -n -e 'add_synonym_variant\.py' -e 'import add_synonym_variant$' -e 'single\.add_synonym_variant$' -e 'single\.add_synonym_variant ' -- ':!kamma'`
  prints nothing.
- `git grep -n 'add_synonym_variant.json' -- tools/paths.py` prints one line: the file that stays.
