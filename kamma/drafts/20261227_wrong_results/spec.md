# Spec: Wrong results in the webapp, GoldenDict and Anki

- **Status:** draft, not approved. Nothing below is implemented.
- **Issue:** https://github.com/sasanarakkha/dpd-db-sbs/issues/62
- **Origin:** audit of the fork-local code (parent issue #66), 2026-12-25 at commit `0068412a3`.
- **Needs:** nothing. **Tier:** Fast.
- **Plan:** `plan.md` in this folder.
- **To start:** move this folder to `kamma/threads/` after approval.

**How sure each finding is**
- **[V]** read in the source or measured in the live database (read-only) by the main session.
- **[R]** reported by an audit agent and not read again. Check it before fixing.

No finding was reproduced against Anki or the live database. The failure cases come from reading the code.

## B. Wrong results

### Webapp
- **B10 [V]** Russian suggestions are almost empty. `exporter/webapp/preloads_ru.py` asks for keys with an English
  **and** a Russian entry: 3 of 33,875.
- **B11 [V]** 25 words with several links show one broken link. The fork added `"link"` to `convert_newlines()` in
  `exporter/webapp/data_classes.py`, so `link_list` can no longer split them.
- **B12 [V]** Bold search on the SBS page answers in Russian. `static/app.js:382` always calls `/bd_search`, which
  renders the Russian template.
- **B13 [R]** The Russian grammar table translates two Pāḷi headwords, `ve` and `sandhi`, as if they were grammar
  terms (`data_classes_ru.py:133`).

### GoldenDict and Anki
- **B14 [V]** The last credit, Sāsanarakkha Buddhist Sanctuary, is never shown in the RU and SBS help
  (`export_help_ru.py:326`, `export_help_sbs.py:332`). Upstream fixed this with `list_open`.
- **B15 [R]** The Russian GoldenDict has no "cite" entry. Upstream and SBS have one.
- **B16 [R]** `family_idiom_ru.py` and `family_set_ru.py` do not run when only `make_ebook` is on. Upstream does.
- **B17 [R]** `anki_csv.py` can combine source, sutta and example from different places (3 words).
  `dps_anki_updater.py:209` compares a number with text, so "deleted" is always 0. `sbs_anki_updater.py:364` sets
  `card.lapse` instead of `lapses`.
- **B18 [V]** `needs_sbs_example_button` in `db/models.py` checks chapter 1 for example 2. No row is affected today.
