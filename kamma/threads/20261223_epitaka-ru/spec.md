# Russian DPD in ePitaka

GitHub issue: https://github.com/sasanarakkha/dpd-db-sbs/issues/52 ("make exporter to the ePitaka": localize `exporter/epitaka/epitaka_exporter.py` similarly to the TPR exporter).

## Overview

Make the Russian DPD content available in the ePitaka app on the owner's Mac.

The upstream script generates nothing. It copies `exporter/share/dpd-mobile.db` (built by `exporter/mobile/mobile_exporter.py`) over the app's file. That DB has no Russian, and the app's schema has no Russian fields, so a line-by-line shadow would have nothing to localize.

Two steps, the second conditional:

1. **MDX import, no code.** The owner imports the existing `exporter/share/ru-dpd-mdict.mdx` through ePitaka's own MDX dictionary import. If the owner is satisfied, no code is written.
2. **Exporter, only if the owner says the import falls short.** `exporter/epitaka/epitaka_exporter_ru.py` writes Russian DPD into the app's `dpd-mobile.db` as one extra dictionary.

Rejected: merging Russian into `meaning_1`. It mixes languages, and the app treats a non-empty `meaning_1` as a completed entry (completion mark, grammar button).

## What it should do (step 2)

- **Config:** obey `[exporter] make_epitaka` and `[epitaka] db_path`, as upstream does.
- **Refuse, changing nothing, when:** the file name is not `dpd-mobile.db`; the file is missing; `db_info.db_schema_version` is not `7`; ePitaka is running (ask the user to close it).
- **Write in one transaction:** delete and reinsert only rows with `dict_id = 'dpd_ru'` in `dict_meta` and `dict_entries`. A failure rolls back. A rerun leaves no duplicates.
- **`dict_meta`:** `dict_id` `dpd_ru`, `name` `DPD Русский`, author, css, `entry_count`.
- **`dict_entries`:** one row per clean lemma, holding all its numbered headwords.
  - `word`: the clean lemma. `word_fuzzy`: `_strip_diacritics_mobile(word)`. `definition_plain`: empty, as in the mobile exporter.
  - `definition_html`, per headword: `lemma_1`, pos, Russian meaning (with "досл." literal meaning), Заметки (`ru_notes`, under the same `needs_ru_notes` condition as `tpr_headword_ru.jinja`), Родствен. (`ru_cognate`).
- **AI translations:** a headword with only `ru_meaning_raw` is included and marked `[пер. ИИ]`.
- **Skipped:** headwords with no `ru_meaning` and no `ru_meaning_raw`. No English fallback.
- **Roots:** each `root_clean` that has a `root_ru_meaning` gets a row, as in `tpr_exporter_ru.py`.

## Verified facts (2026-12-23)

- `dpd.db`: 89,876 headwords; 24,052 have `ru_meaning`; 88,973 have `ru_meaning` or `ru_meaning_raw`; 826 have no `Russian` row; 753 roots have `root_ru_meaning`.
- Installed app: ePitaka 1.2.1, executable name `epitaka`, sandboxed. Its DB is about 1 GB, schema 7, `journal_mode=delete`, with 8 dictionaries in `dict_meta`.
- App DB path: `~/Library/Containers/com.dn.epitaka/Data/Library/Application Support/com.dn.epitaka/dpd-mobile.db`
- App source, https://github.com/dhammanana/epitaka_app at commit ae07686:
  - every `dict_meta` row is added to the dictionary list, new ones at the end (`dictionary_list_provider.dart`);
  - `definition_html` is rendered as HTML under a heading made from `word` (`dict_html_card.dart`);
  - entries match when `word_fuzzy` and then the lower-cased `word` equal the searched clean lemma (`searchDictExact` in `dao.dart`);
  - the app opens the file with `query_only=ON` and expects `journal_mode=DELETE`.
- The app has an MDX import (`lib/features/mdx_dictionary/`). `ru-dpd-mdict.mdx` (182 MB) and `ru-dpd-mdict.mdd` (2 MB) in `exporter/share/` are dated 10 July; `ru-dpd-mdict.zip` is dated 23 December.
- Upstream `open_app()` uses `gtk-launch`, which is Linux-only.
- `config.ini` has no `make_epitaka` and no `[epitaka]` section.
- The 11 tests in `tests/exporter/epitaka/test_epitaka_exporter.py` pass.

## Assumptions & uncertainties

- App 1.2.1 behaves like the source at ae07686. Not tested in the app.
- Root rows can be found by searching the root. Least certain; checked in the app at the end.
- How the MDX import looks and searches is unknown; step 1 answers it.
- Updating DPD inside the app, or running the upstream exporter, replaces the file and erases `dpd_ru`. The script must be rerun after either.

## Constraints

- Do not edit upstream files, including `exporter/epitaka/README.md`.
- The owner edits `config.ini`.
- No commits unless the owner asks.

## How we'll know it's done

- Step 1 is enough: the owner says so. Or:
- Step 2: looking up `dhamma` in ePitaka shows a "DPD Русский" card, and the English entry is unchanged.

## What's not included

- Distribution to other Russian readers.
- Changes to the ePitaka app.
- Wiring into `justfile` or `scripts/bash/make_ru_dpd.sh`.
- Closing and reopening the app automatically.
