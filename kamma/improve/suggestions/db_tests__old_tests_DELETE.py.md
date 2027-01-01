# db_tests/old_tests_DELETE.py

Version: bb8e681547
Kind: archive
Summary: A leftover that nothing uses: upstream moved this file to its archive in January 2026, and the same file already lies in our `archive/db_tests/`.
Audited by: Claude Opus 5.6, effort max, 2027-01-01

## What it does
The old class for the rows of the internal tests, with one function that reads the table and one that
writes it. Since April 2025 `db_tests/db_tests_manager.py` does this work (`InternalTestRow`,
`load_tests`, `save_tests`), and this file got the name `old_tests_DELETE.py`.

## Proposed changes
- Delete `db_tests/old_tests_DELETE.py`. Nothing is lost: `archive/db_tests/old_tests_DELETE.py` is the
  same file, byte for byte (both have the version `bb8e681547`).
- No other line has to go: the file has no test, no entry of its own in `registry.json` (the entry
  `db_tests/` for the whole folder stays) and no line in `fork_checks.yml`.

The evidence:
- Upstream moved it in its commit 4a7d681f4 (2026-01-01). Our sync of 2026-01-02 (1294f1a63) brought the
  new copy, but the old one stayed, because the sync leaves out the folder `db_tests/`.
- No live script imports it. The only import stands in `archive/gui/functions_tests.py`, the old GUI,
  which is not started any more.
- It cannot be started by hand: it has no entry point.

## Checks before applying
- `git grep -n -w -e 'old_tests_DELETE' -- ':!kamma'` prints only
  `archive/gui/functions_tests.py:18:from db_tests.old_tests_DELETE import InternalTestRow`.
- `cmp db_tests/old_tests_DELETE.py archive/db_tests/old_tests_DELETE.py` prints nothing.
