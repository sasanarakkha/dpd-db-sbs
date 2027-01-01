> **Waits for:** a reply to the proposal in https://github.com/digitalpalidictionary/dpd-db/issues/250 (last checked: 2027-01-01)

# Spec: find examples for missing words with the analyzer

GitHub issue: https://github.com/digitalpalidictionary/dpd-db/issues/250

Status: proposal, open for better ideas. No code has been written.

## Overview

In Pass2Pre, the editor chooses the headword and the example sentence for each
word by hand. The analyzer (`exporter/analysis/`) can propose both. This thread
connects the two, for any book in the GUI's book list, and keeps the editor's
review of every word.

## Current behaviour (verified in code and data, 2026-12-23)

- **Pass 2 flow:** Pass2Pre saves choices to `matched` in
  `gui2/data/pass2_pre_<book>.json`. Pass2Auto turns them into entries in
  `gui2/data/pass2_auto.json`. The editor reviews and saves each in Pass2Add.
- **One passage per source:** `book_to_verses.py` keeps one passage per source
  code. That suits DHP, where a source is one verse, but not other books.
  Theragāthā keeps 265 of 3,246 extracted passages, covering 543 of its 2,141
  missing-example words.
- **Not every passage is needed.** A greedy selection covers all
  missing-example words with these passage counts. Words found only through the
  deconstructor are not included, so real counts will be higher.
  - DHP: 319 of 888
  - Therīgāthā: 441 of 1,217
  - Majjhima vol. 1 (`mn1`): 619 of 6,077
  - Suttanipāta: 849 of 2,857
  - Theragāthā: 1,090 of 3,246
- **DHP is nearly finished:** its analysis reaches 22 headwords that still
  count as missing a sutta example.
- **Wrong picks happen:** among those 22, several look wrong, such as
  `ramatī` → `ramanta`, `jāyatī` → `jāyanta` and `manujā` → `manu`.
- **`ai_score` cannot flag doubtful picks:** it is 10 for every top choice in
  the DHP analysis.
- **DHP does not show the AI's accuracy:** 1,616 of its 4,982 tokens were
  settled by examples already in the database (`pre_match_db_examples`), not by
  the AI.
- **Crash:** `collect_all_ids` in `example_bolding.py` raises `TypeError` on the
  real DHP analysis when a component's `ai_score` is null.
- **Large output:** the DHP analysis is 98 MB, and `ai_batch_translate.py`
  rewrites the whole file after every verse.

## Options considered

- **A. Command-line bridge into pass 2 (proposed).** Analyzer picks go into the
  existing `matched` file. Pass2Auto and Pass2Add work unchanged.
- **B. A, plus a button in Pass2Pre.** The GUI would also have to run, show and
  stop a long AI job. Better decided after A's results are known.
- **C. A new pass 3 tab.** The most work, and it repeats Pass2Add's review.

## What it should do

A new script, `exporter/analysis/pass2_examples.py`, with two commands.
`--book` takes the GUI book name (`thi`, `th`, `mn`).

### `prepare --book thi [--limit 100]`

- Finds the book's words that are missing an example, by Pass2Pre's own rules,
  including the looser rule for commentaries and deconstructor-only words.
- Skips variants, spelling mistakes, words already matched or rejected, and
  words in passages that were already analysed.
- Picks the fewest passages that cover the remaining words, ignoring headings.
- Writes `input/thi_missing_1.json`, then `_2` and so on, in the format
  `ai_batch_translate.py` already reads. Parts keep the output files small.
- Gives each passage a unique `num`, such as `THI73#4`, because
  `ai_batch_translate.py` uses `num` to skip finished passages.

### AI step (existing command, unchanged)

`uv run python exporter/analysis/ai_batch_translate.py --book thi_missing_1`

### `load --book thi [--dry-run]`

- Collects every chosen headword, compound components included, that still lacks
  an example by the same rules.
- Adds each to `matched`, with source (`THI73`, without `#4`), sutta and the
  bolded sentence.
- Adds words with no headword to `gui2/data/pass2_new_words.json`, which
  Pass2Add already opens.
- Never replaces an existing entry, and skips headwords rejected in Pass2Pre or
  already waiting in `pass2_auto.json`.

## Constraints

- The script never writes to `dpd.db`. Examples are saved only in Pass2Add.
- `load` must run with the GUI closed: an open Pass2Pre holds the file in memory
  and would overwrite the new entries.
- No changes to GUI code, `book_to_verses.py` or `ai_batch_translate.py`.

## Assumptions and uncertainties

- AI time and quota per passage are unknown; the pilot measures them.
- Accuracy outside DHP is unknown, and prose may do worse than verse.
- A unique `num` never equals a database source. The analyzer still recognises
  known examples by their text, but no longer ranks an exact source match
  higher. This should not matter for words that have no example.
- `matched` holds one headword per word form. If two headwords share a form, the
  first is queued and the other is reported, to be loaded later.
- Pass1Auto already finds words absent from the database, so this thread only
  collects those that turn up in analysed passages.

## How we'll know it's done

- A 20-passage Therīgāthā pilot runs from `prepare` to words opened in Pass2Add
  with source, sutta and example filled in.
- The editor judges every pilot pick, and the share of correct ones is recorded.

## Not included

- A GUI button or a pass 3 tab.
- Saving to `example_1` without review.
- SBS or Russian fields, and changes to `fill_dhp_examples.py`.
- Full-book AI runs.

## Open questions

- Is there a better place for this than the `matched` file of Pass2Pre?
- How could doubtful picks be flagged, since `ai_score` does not separate them?
- When several passages contain a word, how should the best example be chosen?
  The current proposal prefers passages that cover the most missing words.
- Which book should come after the pilot?
