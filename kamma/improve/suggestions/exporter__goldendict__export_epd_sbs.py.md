# exporter/goldendict/export_epd_sbs.py

Version: 478985fd92
Kind: change
Summary: The SBS dictionary builds about 17 seconds faster (20 with Russian words, 35 with Tamil words), because the same header is no longer made again for every single word.
Approved: 2027-01-01
Behaviour: same
Live run: none
Audited by: Opus 5.6, 2026-12-31

## What it does
Makes the part "English to Pāḷi" of the SBS GoldenDict, on request with Russian and Tamil words added.
`exporter/goldendict/main_sbs.py` calls it.

## Proposed changes
1. **The header is made once** — the script says so in a comment, but still made it for every word
   (80,097 English ones, 113,969 with Russian, 190,132 with Tamil) and threw it away. Now every word gets
   a plain dictionary, as in `export_rpd.py`. Measured: 19 seconds become 1.6, with Russian 23 become
   2.5, with Tamil 39 become 3.8, and the result is the same each time.
2. **One function instead of three equal blocks** — `_add_entries` for English, Russian and Tamil.
3. **Type hints.** The description in `registry.json` names the first point.

## Checks before applying
None.

## Tests
`tests/exporter/goldendict/test_export_epd_sbs.py` (new; add it to fork_checks.yml)
- Three words in `Lookup`: one only English, one with English, Russian and Tamil, one only Tamil.
  - both flags off: two entries, only the English lines.
  - both flags on: three entries; the lines of the second word stand in the order English, Russian,
    Tamil, with `<br>` between them; the word that is only Tamil comes last.
- Nothing in `Lookup`: an empty list, and the sizes stay 0.
- The sizes: `epd` is the sum of the lengths of all `definition_html`, `epd_header` the length of the
  header times the number of entries.
All of them the same before and after.

## Live run
None.

## Not changing
The names and the arguments of `generate_epd_html`: `main_sbs.py` uses them.
