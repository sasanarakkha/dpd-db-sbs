# Audit the Russian pages against the English pages

**Need:** Some `docs_rus` pages may lack content of their English page, although their last commit is not older.

**Idea:** Read each pair below, and queue the real gaps in `kamma/upstream_sync/docs_translation_queue.md`.

**From:** thread `20261228_sync_leftovers`, 2027-01-01, issue sasanarakkha/dpd-db-sbs#64. A comparison of headings,
list items, code blocks, images and external links in the pairs that are not queued flagged 27 of 65:

- `bibliography.md`, `index.md`, `license.md`, `other_dicts.md`
- `features/variants.md`, `feedback/bug_report.md`, `goldendict/advanced.md`
- `install/`: `android_dicttango.md`, `anki.md`, `apple_dict.md`, `browser_extension.md`, `ios.md`, `linux.md`,
  `mac.md`, `update.md`, `win.md`
- `technical/`: `dpd_headwords_table.md`, `index.md`, `project_folder_structure.md`, `style_guide_for_dpd_entries.md`
- `webapp/`: `api_dicttango.md`, `api_goldendict.md`, `cst_bold_def.md`, `database_query.md`,
  `dictionary_display.md`, `search.md`, `settings.md`

**Not checked:** no page was read. Some differences may be intentional local changes.
