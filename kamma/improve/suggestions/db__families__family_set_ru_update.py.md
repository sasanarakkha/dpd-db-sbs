# db/families/family_set_ru_update.py

Version: 41628714c8
Kind: change
Summary: A Russian set name that the AI returns in bold is no longer saved with a star in front of it (`*монахи`).
Approved: 2027-01-01
Behaviour: a name that the AI returns in bold is saved without a star; everything else stays the same.
Live run: ask, if a set has no Russian name yet, it sends the set names to the AI and rewrites shared_data/rus/sets_ru.tsv; at present none is missing, so it only reads
Audited by: Claude Opus 5.6, effort max, 2027-01-01

## What it does
Looks for family sets that have no Russian name in `shared_data/rus/sets_ru.tsv`, asks the AI to
translate them and adds them to this file. `scripts/bash/generate_components.sh` starts it in every
build, just before `family_set_ru.py`, which needs the names.

## Proposed changes
- Bold marks are removed first, then numbers, dashes and stars — until now the rule for stars took one
  of the two stars of `**монахи**`, so the rule for bold did not match any more, and `*монахи` was saved.
  The three test cases for bold had frozen this wrong result. The saved file has no such name today.
- The file is written as UTF-8, as it is read — until now the computer's default decided.
- "saving sets_ru.tsv ... ok" on one line, as in the other scripts.

## Checks before applying
None.

## Tests
`tests/db/families/test_family_set_ru_update.py`, `tests/tools/test_tools_for_ru_exporter.py`
- `_clean_translated_lines`, in the fixture file `tests/db/families/family_set_ru_update_fixtures.json`:
  `**монахи**` gives `*монахи` today and `монахи` after the change; `2. **монахи**` the same;
  `- **слово**` gives `*слово` today and `слово` after the change. New case `**1. монахи**`:
  `*1. монахи` today, `монахи` after the change. All other cases stay the same.
- New: the whole `main()` with a small database in memory, a `sets_ru.tsv` in `tmp_path` (the path stands
  in `RuPaths().sets_ru_path` and in `tools.tools_for_ru_exporter.rupth.sets_ru_path`) and a stand-in
  for `AIManager` (it is the network):
  - two sets, one is missing in the file, the AI answers `монахи`: the file has both, sorted by name,
    with the line end `\r\n`. Same before and after. The AI answers `**монахи**`: saved with a star
    today, without it after the change.
  - the AI answers two lines for one missing set, or nothing: the file stays as it was.
  - nothing is missing: the AI is not asked, the file stays as it was. Headwords with the sets `+` and
    ` ` do not count as missing.
  All of these are the same before and after, except the star.

## Live run
`uv run python db/families/family_set_ru_update.py`. A few seconds. Good result: "No missing sets found."
With a missing set: the line "Translated: ... -> ..." for each, and "saving sets_ru.tsv ... ok". Then
look at `git diff shared_data/rus/sets_ru.tsv`.

## Not changing
- Names that are in the file but no longer in the database (70 at present) stay there: they cost
  nothing, and a set may come back.
- If the AI fails, the build goes on. The next script then names every set without a Russian name in red.
