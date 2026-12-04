# handoff.md — Route new "Grammar Pali Class" Anki cards into their subdecks automatically

- **Origin:** conversation on 2026-12-04, after running `scripts/cl_dps/decks`. No thread exists yet.
- **Status:** a first implementation exists (see "Implemented so far" at the end), written ad hoc in a chat session with no kamma thread, no spec and no tests. The original analysis below is kept as written. **The owner wants this work double-checked by the pro model before it is relied on.**
- **Next session:** review the implementation (checklist at the end), then decide whether to adopt it as is, or turn it into a kamma thread with `/kamma:1-plan`.
- **Markers:** **(user)** = decided by the user. **(verified)** = checked in source on 2026-12-04. **(unverified)** = verify before relying on it.

## Problem

New cards for **Vocab Pali Class** land in the right subdeck (`Vocab Pali Class::NN.Class`), but new cards for **Grammar Pali Class** land in the top-level deck. The user then moves them by hand. **(user)**

## Cause (verified)

- Vocab is DB-sourced: `deck_selector()` in `scripts/export/sbs_anki_updater.py` builds `Vocab Pali Class::NN.Class` from `i.sbs.class_anki`.
- Grammar is CSV-sourced: `update_from_csv()` (same file) adds a new note with `deck_id = deck_dict[deck_name]`, and `deck_name` is just `"Grammar Pali Class"`. Existing notes are only updated, never moved (`moved: 0` in the run summary).
- The grammar CSVs written by `scripts/work_with_csv/anki_class_grammar.py` into `temp/anki_csvs/pali_class/grammar/` (`cl_sum_gramm.csv`, `cl_sum_sandhi.csv`, `cl_sum_abbr.csv`) carry **no class/subdeck column**. Their columns are the grammar, sandhi and abbreviation layouts only.
- Subdeck names are descriptive (`02.Class: a-masc`, `10.Class: ta-ima-a-pron mana-anta-prp`, `19.Class: samasa`), so the number cannot be turned into a name by formula; they were created by hand.

## The map to use (user)

`/Users/deva/Documents/dpd-pali-courses/kamma/edits/grammar-tsv-map.md` (sibling repo `dpd-pali-courses`). It lists, for each source TSV in `shared_data/pali_class/grammar/`, the **subdeck number** where its cards belong (BPC subdecks 02–14, IPC 16–25, 27). The user wants the updater to use this map to place and move cards automatically.

## Things the planning agent must work out

1. **Where the source TSV is known.** `anki_class_grammar.py` reads per-TSV sheets (`load_grammar_sheets(dpspth.pali_class_grammar_data_dir)`) and concatenates them into the three `cl_sum_*.csv` files. **(unverified)** whether the TSV name survives into the CSV. Probably the generator must add a column (e.g. subdeck number) per row before concatenation; the id column alone is not enough.
2. **Machine-readable map.** The markdown map is for humans. Decide the form: a small tracked data file in this repo (TSV name → subdeck number) generated from or checked against the md map, or parse the md. Do not hard-code it in the updater. Per `CLAUDE.md`, shared code goes in `tools/`.
3. **Subdeck number → full deck name.** Resolve from the live collection's deck list by the `NN.` prefix (decks are `Grammar Pali Class::NN.Class: <text>`), so renaming the descriptive text never breaks routing.
4. **Row-level exceptions** recorded in the map notes (verify each against the TSVs before relying on them):
   - `v_sandhi`: ids 4635 `cattārome` and 4636 `ekova` go to 17, the rest to 16.
   - `samasa`: 4 derivative rows (kitaka, kita, kicca, taddhita) go to `01 Abbrev`, compound rows to 19.
   - `cl_sum_abbr.csv` mixes abbreviation sources (e.g. `19.Class: samasa` holds abbrev-model cards) — check how those split.
5. **Moving existing cards.** Decide scope: only place *new* cards (simple), or also move existing top-level cards and fix cards in the wrong subdeck (the 93 cards added in the 2026-12-04 run are already in the top-level deck). Recommend: new cards first; moving as an explicit, reported second step.
6. **Stale-note deletion and counting.** `delete_stale_csv_notes` and the `top_level = deck_name.split("::")[0]` logic must keep working when notes live in subdecks (they already do for Vocab).
7. **Unmapped TSV.** A TSV with no map entry must fail loudly or fall back to the parent deck with an amber warning, never silently.
8. **Reorder.** `reorder_all_decks()` and `_force_new_only` may need to know about the grammar subdecks (verify).

## Constraints from the repo rules

- `sbs_anki_updater.py`, `anki_class_grammar.py` and `sbs_anki_deck_config.py` are shadow/unique fork files: update `kamma/upstream_sync/registry.json` if any new file is added, then run `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`.
- Add tests under `tests/` for the routing data (map → subdeck, row exceptions), not for UI.
- Before completion: ruff check/format, pyright, pyrefly, targeted pytest on each touched file. Pre-existing failures seen on 2026-12-04 in `tests/test_common_roots_export.py` and `tests/test_common_roots_anki_test_field.py` (`examples` column empty) are unrelated.
- Never run the full pytest suite.

## Related change made earlier in this session (uncommitted)

Anki deck was renamed to `Common Roots Pali Class`; `deck_name` updated in `sbs_anki_deck_config.py`, `sbs_anki_updater.py`, `sbs_anki_schema_snapshot.json` and two tests. `scripts/bash/move_class.sh:104` still writes `Common Roots.apkg` on the fileserver (left as is, owner's call).

## Implemented so far (2026-12-04, uncommitted, no tests, not reviewed)

Chosen approach: **a separate post-update script** instead of changing `sbs_anki_updater.py` (the "place the card when it is created" idea above is NOT done).

### Files touched

- **New** `scripts/export/sbs_anki_move_grammar.py` in dpd-db. Moves cards that sit in the top-level "Grammar Pali Class" deck into their numbered subdeck.
- `scripts/bash/update_decks.sh`: one line added, `uv run python scripts/export/sbs_anki_move_grammar.py`, right after `sbs_anki_updater.py` inside the "need to update SBS Anki collection?" block (before `sbs_anki_templates.py`). The same file's older uncommitted change (the "offline materials for classes" block commented out) is not mine.
- `../dpd-pali-courses/kamma/edits/grammar-tsv-map.md`: intro now states that the file is the only routing source and the shape the script parses; added a last table "Abbreviation cards" with the row `| 01 | abbrev | … |`. The owner's earlier uncommitted edits to that file are untouched.
- `../dpd-pali-courses/kamma/archive/20261204_grammar-tsv-anki-rearrange/grammar-tsv-anki-rearrange.md` (the manual handoff) is NOT updated; it still describes the manual moves.

### How the script works (read the file to confirm)

1. Reads the routing from the map: every markdown table row `| <number> | <bare TSV name> | … |` gives TSV name → subdeck number. Path is fixed: `~/Documents/dpd-pali-courses/kamma/edits/grammar-tsv-map.md`. A TSV listed under two subdecks raises an error; the `abbrev` row is required.
2. Reads every id from `shared_data/pali_class/grammar/*.tsv` (`DPSPaths().pali_class_grammar_data_dir`), id → TSV name. An id in two TSVs aborts the run.
3. Resolves subdeck number → deck by the `NN.` prefix of `Grammar Pali Class::NN.…` (not the descriptive text).
4. Scans only cards directly in the parent deck (`"deck:Grammar Pali Class" -"deck:Grammar Pali Class::*"`), reads the note's `id` field, and calls `col.set_deck()` to move them to the TSV's subdeck. An id in no TSV with note type `pali class abbrev` goes to the `abbrev` subdeck; any other unknown id, or a TSV with no map row, is left in the parent deck and reported in amber.
5. Backs up the collection (`backup_anki_db()` from the updater) before opening it, except with `--dry-run` or `--collection`. Options: `--dry-run`, `--collection <path>`.
6. `set_deck` keeps scheduling and review history (the updater's own `update_deck` resets cards instead).

### Run on the live collection

Earlier in the session an id-hardcoded first version of this script moved the pending batch on the live collection (after the owner closed Anki): 189 cards = 76 BPC + 14 IPC + 3 IPC 23–28 new notes, plus 4 relabelled `mx_sandhi` notes 5012–5015 moved to subdeck 18. Backups: `~/Library/Application Support/Anki2/decks/local_backup/collection_20261203234956.anki2` (before the move) and `collection_20261203234938.anki2` (from a failed attempt, Anki was open). The current map-driven version has never been run on the live collection (nothing was left in the parent deck to move). The result of the live run was not re-checked in Anki afterwards, only the script's own report.

### Tested (on copies of the collection only)

- Map-driven routing vs the 4,509 cards now in subdecks: all agree except 4 `v_sandhi` cards (in 17, map says 16) and 4 `samasa` cards (in 01, map says 19): the two documented split TSVs.
- All 66 TSVs on disk are in the map and vice versa (apart from `abbrev`).
- Simulated new cards (cards pushed back to the parent deck on a copy) were moved to the right subdecks; a second run moved nothing. The grammar-card path was tested with the earlier table version; the map-driven version was tested only with abbreviation cards.
- ruff check/format, pyright and pyrefly pass.

### NOT done / for the reviewer to check

- **Unit tests:** `tests/test_sbs_anki_move_grammar.py` (4 tests: map parsing, row overrides, bad-override check, duplicate ids) was added later on 2026-12-04. Nothing tests the Anki moving itself.
- **Row overrides (added later on 2026-12-04):** the map's last table `Row overrides` (`Subdeck | TSV | Column | Value`) routes single rows: `irr_base` patterns Passive/Causative/Causative Passive → 24, `samasa` 55554–55556 → 27, 55557 → 25. `v_sandhi` 4635/4636 and `samasa` rows now sit in 16 and 19/27/25 (moved live, backups `…235532.anki2` and `…235738.anki2`), and `abs`, `ger`, `adv_place` → 08, `inf` → 09, `roots` → 03 were changed in the map and moved live (274 cards in the second batch). `irr_base` `Causative Future Base` (6262) was also moved to 24 and added as an override; `samasa` overrides are now `id 55557 → 25` and `type derivatives → 27` (compounds stay 19, so new rows of both kinds route by themselves). Still unrouted: `taddhita` class-26 rows (no subdeck 26). Tests: 5. The script bad-override check (unknown TSV/column/value) aborts the run before any move. Existing cards are never moved, only parent-deck ones.
- **Not placed at creation:** the updater still adds new notes to the parent deck; the script fixes it afterwards. Points 1, 5, 6 and 8 of the original analysis were not investigated (stale-note deletion, `reorder_all_decks`, `_force_new_only` with the script).
- **`kamma/upstream_sync/registry.json`:** the new file is not registered and `validate_registry.py` was not run (the constraints above require it for new files).
- **Not in the root README script registry** of dpd-db or of dpd-pali-courses.
- **Map file path is hardcoded** to `~/Documents/dpd-pali-courses/...`; no `config.ini` / `DPSPaths` entry.
- **Backup timing:** `update_decks.sh` runs the script after the updater, which already made its own backup; the script makes a second one. Check whether that is wanted.
- **`update_decks.sh` change only syntax-checked** (`bash -n`), never run end to end.
- The `ABBREV_MODEL` branch uses `# type: ignore[index]` on `note.note_type()`; the type checkers pass, but the form is worth reviewing.

## Next decision

Review the implementation with the pro model, then decide: adopt the post-update script as the solution (add tests, registry entry, README line, row-level exceptions if wanted), or replace it with routing inside the updater as the original plan proposed.

## Update log (appended 2026-12-04, later in the same session; earlier text above is kept)

Read this after "Implemented so far": it says what changed since, and which earlier statements are superseded. Everything is still uncommitted and has not been reviewed by the pro model.

### Superseded statements (original wording kept here as history)

Two bullets of "NOT done / for the reviewer to check" were later edited in place. Their first wording was:

- "**No unit tests** (the project rule asks for tests on routing data: map parsing, `v_sandhi`/`samasa` exceptions, unmapped TSV)." Now: 5 tests exist, see below.
- "**Row-level exceptions not implemented:** new `v_sandhi` rows go to 16 (map notes say 4635/4636 are in 17) and new `samasa` rows to 19 (4 derivative rows are in 01). Existing cards are never moved, only parent-deck ones." Now: row overrides exist, and those 8 cards were moved (see below).

Also superseded: the map-notes claim that `v_sandhi` 4635/4636 sit in 17 and `samasa` 55554–55557 in 01. They sit in 16 and in 27/25 now.

### Live-collection changes after "Run on the live collection" (Anki closed each time, backup before each)

1. **8 split-TSV cards** (on the owner's request): `v_sandhi` 4635, 4636 from 17 to 16; `samasa` 55554–55557 from 01 to 19. Backup `collection_20261203235532.anki2`.
2. **Optional placement items, 274 cards** (on the owner's request, "move optional items according to proper place"): `abs` 28, `ger` 44, `adv_place` 42 from 07 to 08; `inf` 28 from 08 to 09; `roots` 8 from 04 to 03; `irr_base` rows with pattern Passive, Causative, Causative Passive 120 cards from 22 to 24; `samasa` 55554–55556 from 19 to 27 and 55557 from 19 to 25. Backup `collection_20261203235738.anki2`. Judgment calls: the `samasa` split by lesson page (kitaka, kita, kicca = class 27; taddhita = class 25) was my choice; `taddhita` stays in 25 because there is no subdeck 26.
3. **`irr_base` 6262** (Causative Future Base) 2 cards from 22 to 24 (owner: "irr_base please do so"). Backup `collection_20261204000035.anki2`.
4. After step 3 a check on a copy of the live collection found 0 cards in the parent deck and 4,517 of 4,517 grammar cards in the subdeck the map assigns (no mismatches). Not checked: review history after `set_deck`, card contents, counts in the Anki app.
5. The 8 expected deletions of the manual handoff (v_sandhi 464609, 46720, 46721; change_s 56563; assim 49282, 4936; c_sandhi 46291; reflx 5706) were confirmed absent; no TSV id lacks a note except the 30 `upasagga` rows with empty `example` (intentional).

### Code and map changes after "Files touched"

- `scripts/export/sbs_anki_move_grammar.py` now reads, besides the main TSV → subdeck rows, a **Row overrides** table from the map (header `Subdeck | TSV | Column | Value`; first matching override wins; `Column` can be `id`). Before any move it validates every override (unknown TSV, unknown column, value no row has) and aborts on a bad one. Functions: `load_map`, `load_rows`, `target_subdeck`, `check_overrides`; `load_tsv_subdeck` and `load_id_to_tsv` of the first version no longer exist.
- `../dpd-pali-courses/kamma/edits/grammar-tsv-map.md`: `abs`, `ger`, `adv_place` now 08, `inf` 09, `roots` 03 in the main tables; the "Split TSVs" and "Subdeck ≠ lesson class" notes were rewritten (the old "Split TSVs" wording was already committed in the courses repo, so `git log -p` on that file shows it; the old "Subdeck ≠ lesson class" wording likewise, apart from the owner's own uncommitted line "A new row goes to the TSV's subdeck."); new last section "Row overrides" with `irr_base` Passive/Causative/Causative Passive/Causative Future Base → 24, `samasa` id 55557 → 25 and `samasa` type `derivatives` → 27 (compounds stay 19, so new rows of both kinds route by themselves; a new derivative row defaults to 27, which is my guess).
- `tests/test_sbs_anki_move_grammar.py` (new, 5 tests, all pass): map parsing, override beats TSV subdeck, bad-override detection, ids in two TSVs, specific override listed before a general rule. Nothing tests the Anki moving itself.
- ruff, pyright and pyrefly passed on the script and the tests when last run.

### Still open

- `taddhita` class-26 rows have no override (no subdeck 26).
- Items from "NOT done / for the reviewer to check" that were NOT addressed: not placed at card creation; `registry.json` entry and `validate_registry.py`; README script registry; hardcoded map path; second backup per run; `update_decks.sh` change only syntax-checked; the `type: ignore[index]` form.
- The manual handoff `../dpd-pali-courses/kamma/archive/20261204_grammar-tsv-anki-rearrange/grammar-tsv-anki-rearrange.md` has a matching appended status section.
