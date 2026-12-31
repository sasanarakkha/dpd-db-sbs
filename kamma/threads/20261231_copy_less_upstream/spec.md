> **Not approved:** confirm with the user before you start.

# Spec: Copy less code from upstream

- **Issue:** https://github.com/sasanarakkha/dpd-db-sbs/issues/65
- **Origin:** audit of the fork-local code (parent issue #66), 2026-12-25 at commit `0068412a3`.
- **Needs:** #60 (done), #61, #62; #52 for path files and help pages. **Tier:** Pro.
- **Plan:** `plan.md` in this folder.
- **Moved 2026-12-31** from the draft `7_20261227_copy_less_upstream`.

**How sure each finding is**
- **[V]** read in the source or measured in the live database (read-only) by the main session.
- **[R]** reported by an audit agent and not read again. Check it before fixing.

No finding was reproduced against Anki or the live database. The failure cases come from reading the code.

## Relation to other open work

- `20261223_auto_bold_examples` changes the DPS example field. Do E4 after it.
- `20261231_small_fixes` changes the same DPS files. Do E4 after it.
- `20261231_fork_cleanup` deletes unused code. Do it before this thread.
- `20261223_epitaka-ru` touches `make_ru_dpd.sh` and `tools_for_ru_exporter.py`. ~~Do E3 and E5 after it.~~
  Owner, 2026-12-31: ePitaka comes last, perhaps never, so E3 and E5 do not wait for it.

## E. Structure

Principle: **a shadow imports upstream and overrides only the local part.** `KindleDataRu` already works this way.
Then upstream fixes arrive by themselves, and there is less to compare at each sync.

- **E1. One module for fork TSV files, `tools/fork_tsv.py`.** Four scripts write these files in four ways. One place
  for the table list, safe writing, a check for sudden row loss, and ID replacement. Part of #60.
- **E2. SBS webapp templates [V].** 18 of 30 are identical to upstream, 10 differ by a few lines, and only
  `dpd_headword.html` and `home.html` really differ. Look in `sbs_templates` first, then in upstream's `templates`.
- **E3. Path classes.** Remove unused attributes. Let `RuPaths` inherit from `ProjectPaths` and keep only what differs.
- **E4. DPS GUI classes.** Subclass `ExampleStashManager` and the dialog part of `GuiTestManager`. Let
  `DpsExampleField` reuse upstream's constructor. Move database writes from `dps_view.py` to `dps_db_helpers.py`.
- **E5. Help exporters.** One shared RU/SBS module that calls upstream's `add_thanks`, `add_bibliography` and
  `add_citation`. It also fixes B14 and B15 for good.
- **E6. Anki rows.** `get_example_for_class`, `get_paritta_source` and `get_feedback` exist in both `anki_csv.py` and
  `sbs_anki_deck_config.py` [V], and the copies already differ [R]. Move them to one module.

Options considered for the shadows:
1. Keep full copies: no work now, the same cost at every sync.
2. **Override only the local part (recommended).**
3. One language setting for all exporters: cleanest, but too large a rewrite now, and far from upstream's shape.
