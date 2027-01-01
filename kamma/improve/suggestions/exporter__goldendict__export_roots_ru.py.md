# exporter/goldendict/export_roots_ru.py

Version: 71b5475900
Kind: change
Summary: The Russian root export is written like its upstream model again, so the next sync has less to compare.
Approved: 2027-01-01
Behaviour: same
Live run: none
Audited by: Opus 5.6, 2026-12-31

## What it does
Makes the part "roots" of the Russian GoldenDict. `exporter/goldendict/main_ru.py` calls it.

## Proposed changes
The rule: where our file differs from `exporter/goldendict/export_roots.py` only in the way it is
written, take the form of upstream.
1. `dict`, `list`, `tuple` instead of `typing.Dict`, `List`, `Tuple`; `set[str]` instead of `set`.
2. No counter: `for r in roots_db`.
3. The template is fetched once, before the loop.
4. `x.replace("√", "")` instead of `re.sub("√", "", x)`, and no `import re`.
5. `RootsData(r, roots_count_dict, pth, jinja_env, frs)` on one line, with upstream's comment.

The exceptions, because they are ours: the parameter `rupth`, `RootsData` from `data_classes_dps`, the
folder `ru_components/templates`, the template `root_headword_ru.jinja`, and
`size_dict["root_definition"] += len(final_html)`.

## Checks before applying
None.

## Tests
`tests/exporter/goldendict/test_export_roots_ru.py` (new; add it to fork_checks.yml)
- Two roots, one with two word families, one with none: two entries in the order of the database; the
  synonyms of the first hold the root and both families, with and without "√"; those of the second only
  the root. Compare them as sets, the order is by chance.
- The sizes: `root_definition` is the sum of the lengths of all `definition_html`.
All of them the same before and after.

## Live run
None.

## Not changing
The names and the arguments of `generate_root_html`: `main_ru.py` uses them.
