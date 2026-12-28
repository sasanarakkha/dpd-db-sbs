# Spec: DPS tab: lost and wrong data

- **Status:** moved to `kamma/threads/` on 2026-12-28 at the owner's request, for `/kamma:2-do`. Nothing below is
  implemented. All owner decisions are answered.
- **Issue:** https://github.com/sasanarakkha/dpd-db-sbs/issues/61
- **Origin:** audit of the fork-local code (parent issue #66), 2026-12-25 at commit `0068412a3`.
- **Needs:** #60 (done). **Tier:** Pro.
- **Plan:** `plan.md` in this folder.

**How sure each finding is**
- **[V]** read in the source or measured in the live database (read-only) by the main session.
- **[R]** reported by an audit agent and not read again. Check it before fixing.

No finding was reproduced against Anki or the live database. The failure cases come from reading the code.

## Relation to other open work

- `20261223_auto_bold_examples` changes the DPS example field. Do E4 after it.

## B. Wrong results: GUI
- **B1 [V]** Edits to `extra_source`, `extra_sutta` and `extra_example` are lost. The DPS tab shows the fields, but
  the prefix lists in `dps_view.py:621` and `dps_preview.py:43` have no `extra_`. 7,274 rows use them.
  *Owner decision 1.*
- **B2 [V]** DPS and Pass2Add share one stash file. `dps_example_stash_manager.py:13` uses upstream's path, although
  `DPSPaths.example_stash_json_path` exists. Both use the keys `last` and `stash`, in different formats.
- **B3 [V]** An unreadable test file counts as "All tests passed". `dps_test_manager.py:92-97` hides every error and
  returns no tests. `add_exception()` (line 504) returns `True` even when saving failed.
- **B4 [V]** Changing `class_example_translation` changes every row with the same old text (`dps_view.py:603`). 25
  translations are shared by different sentences, 166 rows in total. The preview does not say so.
- **B5 [V]** Every save creates an SBS row, even an empty one (`dps_view.py:579`). This probably explains the 2,121
  rows with no content.
- **B6 [V]** `sbs_class`, `class_anki` and `sbs_index` are number columns that also hold empty text (4,602, 11,865
  and 12,473 rows). The "Next Note" filter `sbs_index != 0` (`dps_view.py:378`) therefore accepts empty values.
- **B7 [R]** A second comment on a word already processed is never shown, because only the word ID is remembered.
- **B8 [R]** `dps_id` can be edited, and passed tests stay valid after a field is edited. A changed ID writes the
  form to another word.
- **B9 [R]** Upstream fixes missing in `dps_example_field.py`: OK with no example chosen fails, Enter loses focus in
  the bold field, tool rows do not wrap at half-screen width.

## Left over from #60

- The stash and test-manager JSON files are still not written safely (part of A8).

## Owner decisions

**Answered 2026-12-27:** the owner accepted the recommendation.

1. **Extra fields (B1):** save them from the DPS tab, or make them read-only? Recommended: save them.
4. **Class translations (B4):** when the text is shared, update all rows, only rows with the same sentence, or ask?
   Recommended: only rows with the same sentence, and show the number in the preview.

**Answered 2026-12-28:** the owner chose option a.

5. **Number columns (B6):** cleaning them once does not last. The empty text comes back from four places:
   `scripts/build/db_rebuild_from_tsv_dps.py` (an empty TSV cell is loaded as `""`), `default=""` on `sbs_class` and
   `class_anki` in `db/models.py`, `SBS.calculate_index()` (returns `""`), and `scripts/change_in_db/class_relation.py`.
   - a. Leave the columns as they are and correct only the "Next Note" filter, in the query and in the Python check
     (`sbs_index` must be neither `None`, `""` nor 0). **Recommended:** the filter is the only fault found.
   - b. Change all four places as well, then clean the old data.
