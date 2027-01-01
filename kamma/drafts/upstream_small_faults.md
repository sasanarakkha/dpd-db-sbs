# Draft for upstream (task 4.1). Not posted: the owner posts it.

Checked in upstream `main` at `d93bc1cbb`, 2026-12-31, by reading the code.

**Title:** Four small faults found while working on our fork

---

I found four small faults. I can send a pull request if you want.

1. **Lapses are not reset.** `exporter/anki/anki_updater.py`, line 422: `card.lapse = 0`. The field in Anki is
   `card.lapses`, so the lapses are not reset.
2. **OK can take the old example.** `gui2/dpd_fields_examples.py`: `example_index` keeps the last choice. If I search again
   and press OK without choosing, it takes the example with the old number. Fix: set `self.example_index = ""` at the start
   of `choose_example()`.
3. **A `.DS_Store` file can stop the rebuild.** `db/variants/extract_variants_from_sc.py`, line 38: `rglob("*")` takes every
   file, and each one is read as JSON. macOS can put `.DS_Store` files there. Fix: `rglob("*.json")`.
4. **Exceptions of a test can be lost.** `db_tests/db_tests_manager.py`, `InternalTestRow`: if the `exceptions` cell is
   damaged, it becomes an empty list. The next save writes the empty list, and the old exceptions are gone. Maybe the
   file should not be saved in this case.
