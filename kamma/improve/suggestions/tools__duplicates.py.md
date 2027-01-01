# tools/duplicates.py

Version: ed10bb22dc
Kind: change
Summary: If a backup file has an ID twice, the rebuild of the database now names the lines where you really find it in the file.
Behaviour: other line numbers in that error message, as soon as cells with line breaks stand above the row; which IDs count as double stays the same.
Live run: none
Tested: no, 9f258a429c
Audited by: Claude Opus 5.6, 2026-12-31

## What it does
Finds values that stand more than once in a column of a TSV file. `scripts/build/db_rebuild_from_tsv_dps.py` uses it to check the backup files. If an ID is there twice, it stops, names the lines and asks you to repair the file.

## Proposed changes
- Line numbers: the script counted rows, not lines. In `sbs.tsv` 16,019 rows take 39,458 lines, so the named line could be many thousands of lines away from the fault.
- One list of lines for each value instead of a counter and a list — the counter held nothing that the list does not say.
- A first line that says what the module is for — it was missing.

## Checks before applying
- `git grep -l -w --untracked -e 'values_seen' -- ':!kamma/archive' ':!kamma/threads' ':!kamma/improve'` prints only `tools/duplicates.py`.
- `git grep -l -w --untracked -e 'duplicate_values' -- ':!kamma/archive' ':!kamma/threads' ':!kamma/improve'` prints only `tools/duplicates.py`.

## Tests
`tests/tools/test_duplicates.py` and `tests/scripts/build/test_db_rebuild_from_tsv_dps.py`: double values by name and by position, short and empty rows, wrong columns, a missing file, and new: cells with line breaks.

## Live run
None: a module without an entry point. The old and the new code were compared on three columns of all nine files in `db/backup_tsv/`: the same double values, the same number of places.

## Not changing
- Short rows are still left out. The suggestion before this one removed that check, and a short row would then have stopped the script with an error.
- The name and the arguments of the function.
