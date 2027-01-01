# Draft: repairs in the Anki deck chain

Found 2027-01-01 by `/pipeline-improvement project decks`. The owner agreed to all seven findings on the same day and wants **one thread**
for them. For `/kamma:1-plan`. No GitHub issue.

Four parts, in this order. Each part is complete without the next one and gets its own commit, so the thread can stop after any of them.
Parts 1 to 3 before the next deck release, part 4 before the audit reaches `scripts/export/anki_csv.py`.

How it was measured: the eleven decks of the release of 2026-12-04 against their CSVs in study-tools `temp-push/`, note by note. An
`.apkg` is a zip, the notes are in its `collection.anki21` (SQLite).

## 1. CSVs and cards hold the same words and examples

**Words with only a Dhammapada example are missing in two CSVs.** `dhp_example` is missing in the filters of `dps()`
(`scripts/export/anki_csv.py:734-744`) and `native()` (`:1420-1429`); the deck has it (`sbs_anki_updater.py:263-270`). So `sbs-rus.csv` lacks
1,628 of the 3,088 words of the DHP deck (1,360 with a checked Russian meaning), and `ru-pali-vocab.csv` has 11,049 words, its deck 12,653.
- Add the condition to both filters.
- Write no line without Russian text in `native()` (1,012 today). Importing such a line erases what the reader typed into the field
  `native` (tested with the anki library in an empty collection).

**Examples are missing on the cards** (decided: they come back). `sbs_anki_deck_config.py:272-274` and `:291-293` always write an empty second
example, since the exporter of 2026-04-20. The CSVs have one for 1,159 Roots and 907 Phonetic words, and the card templates show the field.
- Move `get_unique_example_2` (`anki_csv.py:399`) to `anki_rows_sbs.py` and use it in both decks.
- Russian deck (`:373-378`): 111 words have no `example_1` in DPD and get no example. Use the same rule as the CSV, `dps_row` in
  `anki_csv.py`: then take `get_example_for_class`.

**The CSVs use old chant numbers.** `anki_csv.py` chooses by `sbs_index` (`:542`, `:742`, `:1427`), but only `sbs_anki_updater.py:749`
recalculates it, later. In the release, `sbs-pd.csv` has 28 words too many and lacks 16.
- Call `recalculate_all_sbs_indices` in `main()` of `anki_csv.py`, before the first file. It only prints an error and goes on
  (`tools/sbs_table_functions.py:293`).

**Four small faults**
- Seven released CSVs begin with a header line, which Anki imports as a junk card (tested): common-roots, ru-common-roots,
  patimokkha-word-by-word, three grammar files, ru-grammar. Leave it out of the released copies only: the updater reads the files in `temp/`
  by these names.
- The header of `ru_common_roots.csv` names ten columns for two (`anki_csv.py:298-311`).
- Four Pātimokkha words are in the CSV twice (nidānaṃ, cattāro, pārājikā, niṭṭhitā), and their cards show the later sentence. 13 cells in study-tools
  `data/patimokkha_word_by_word.tsv` (lines 222, 528-533, 1617-1619) hold ā as two characters, a and a combining macron. Repair the cells, and normalise to NFC
  when `pat_for_anki.py` reads them.
- Notes of deleted headwords stay for ever, because `sbs_anki_updater.py:411` goes only through existing ones: payatapāṇi (42783) and
  kapitthana 1 (20042), in three decks. Delete them, and stop the update if there are suspiciously many.

**Check:** build all rows from the deck definitions and compare them with the new CSVs: the same words and the same text in every field, except
`marks` in `anki_sbs.csv` (the deck uses tags).

## 2. An error stops the chain

If Anki is still open, the collection cannot be opened (tested: "Anki already open"), `sbs_anki_apkg.py:32-34` ends without an error code, and
old decks go into the release. No sign that it has happened.
- `sbs_anki_apkg.py` (also for a deck that is not found, `:62-63`) and `sbs_anki_templates.py:61-63`: exit code 1.
- `scripts/bash/update_decks.sh:61`: stop if the export fails.
- `scripts/bash/update_decks.sh:14-18` (five steps that write to the database) and `:29-30` (`class_relation.py`,
  `vocab_abbrev_pali_course.py`) go on after an error, because the script has no `set -e`. After `:29-30`, `pali_vocab_push.sh`
  then commits and pushes half-written pages to dpd-pali-courses. Stop at the first error.
- `move_class.sh:27-30`, `move_decks.sh:25-28`: a missing file belongs to the failed copies in the red list, and the script ends with 1.
  `update_decks.sh:76` and `:87` stop before the upload questions.
- study-tools `scripts/upload_asset.sh:66-68` and `scripts/resume_upload.sh:67-70`: no success message after a failed upload.

**Tests:** `tests/scripts/bash/test_move_class.py` and `test_move_decks.py` only look for texts in the scripts. New tests must run the copy function on
temporary folders. In study-tools: `tests/test_upload.py`.

## 3. All class words on the vocabulary pages

397 of the 4,121 words of the class deck are on no vocabulary page of the Pāli course (website and PDF), among them bhagavā (class 2), ayaṃ (5),
yo (7). `vocab_abbrev_pali_course.py:30` needs `sbs_class`, and `class_relation.py` finds none for them.
- Show them from their `class_anki` on, with an empty column "cl." (decided). The sorting at `:38` cannot compare an empty text with a number.
- Report the number of words without a class number.

**Ask while planning:** 31 words with class 0 are on the pages, but not in the class deck. Leave them out?

**Not checked:** how the longer pages look in the PDF and DOCX. The script commits the pages in dpd-pali-courses by itself; a push there publishes
the website, so only with the owner's yes.

## 4. Build each row once

The rows of nine decks are built twice: in eight functions of `anki_csv.py` (lines 447-1413, about 950 lines) and in `sbs_anki_deck_config.py` (384
lines). Part of the faults of part 1 come from that.
- Write the CSVs from `DECKS` (`field_map`) and `deck_selector`. `sbs_anki_schema_snapshot.json` has the order of the fields.
- These stay: `common_roots()` (its deck reads the CSV), `native()`, the files for each class on the file server, and the pages `field-list-*.md`
  (`sbs_anki_fields_check.py` reads them).

**Check:** save all CSVs after part 1, and compare them with the new ones on the same day (the date is in two fields): no difference, byte by byte.

**Not checked:** whether every CSV keeps its own order of rows that way.
