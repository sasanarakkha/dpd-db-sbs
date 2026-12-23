# Findings: infra

Range `ee38f7a84..8dd95f5c0`. Checked with git and read-only file reads. No tests were run: a hook blocks
test runs on scratch paths, so the `db/models.py` simulation was checked by ruff and AST comparison only.

## 1. Classification

| Path | Class | Action |
|---|---|---|
| `.gitignore` | discuss, settled | Manual insert (section 2) |
| `AGENTS.md` | discuss, settled | One rule (section 3) |
| `db/models.py` | discuss, settled | Insert 4 properties; the patch does not apply as is (section 4) |
| `tools/paths.py` | port (verbatim); shadows: no change | Section 5 |
| `scripts/bash/makedict.py` | port (verbatim); shadows: no change | Only drops `--cone` from the mobile exporter; neither `make_dpd.sh` nor `make_ru_dpd.sh` runs it |
| `mkdocs.yaml` | port (verbatim); `mkdocs_ru.yaml` goes to the Docs Track | Section 7 |
| `shared_data/reference/abbreviations.tsv` | port (verbatim); mirror to `reference_ru/` | Section 6 |
| `docs/**` | port (verbatim); translation is the Docs Track | Section 8 |
| `scripts/extractor/*cone*`, `_prompts.py` | delete | No local user. `_word_list.py` and the other helpers stay, as upstream |
| `archive/scripts/*cpd*` | already deleted locally | none |
| `tools/fast_api_utils.py`, `tests/tools/test_fast_api_utils.py` | delete | The first file is owned by webapp/gui2. Its only importer at HEAD is that test. `gui2/main.py` and `gui2/dps_view.py` use `fast_api_utils_dps.py`, which does not import it |
| `tools/docs_update_missing_words.py` | port (verbatim), no RU copy | Upstream docs generator; needs `typst`; imports `gui2.books.sutta_central_books` |
| Other `tools/`, `scripts/`, `db_tests/`, `shared_data/`, `newsletter/`, README, CONTRIBUTING, CITATION, `justfile`, `db/backup_tsv/` | port (verbatim) | No local edits in any changed file |
| `scripts/server_contrib/**`, `scripts/server_dpdict/README.md` | port (verbatim) | Upstream server files. `update-dpd.sh` is unchanged, so `update-dpd-sbs.sh` needs nothing |
| `kamma/**`, `conductor/**` | preserve | `no_sync_files`; not pulled, not deleted |
| `tests/**` | port (verbatim) | Section 10 |
| `resources/*` | excluded | Section 11 |

`.github/`, `pyproject.toml`, `uv.lock`, `.pre-commit-config.yaml` and `.gitmodules` are unchanged in range.

## 2. `.gitignore`

A plain patch fails only because the DPS block follows upstream's last line. Do this:

- After `gui2/data/pass1_auto_removed_*.json` add `gui2/data/pass1_stash*.json`.
- After `/audio/mp3_errors`, before the `# --- DPS / SBS / RU UNIQUE patterns ---` line, add:

```
dpd.db.prev
*_contrib_worktree/

# web-agent-testers: screenshots, logs, browser state
/web-agent-testers/runs/
/web-agent-testers/run/
/web-agent-testers/report/
```

No `pass1_stash*` file, `dpd.db.prev` or `web-agent-testers` exists locally.

## 3. `AGENTS.md`

`CLAUDE.md` is a symlink to `AGENTS.md`. Edit `AGENTS.md` only; never replace the symlink.

Add one bullet at the end of `## Flet` (`gui2/dps_view.py:505` calls `run_task`):

```
- Flet 1.0 `page.run_task` accepts only an `async def` function; a lambda that returns a coroutine raises `TypeError`, and a page whose session has left raises `AttributeError`. Test fakes of `run_task` must raise the same `TypeError`.
```

Skip the rest: contributor server, Missing Words page, Pass1 drafts, PR titles, `egm/` artifacts, nginx, money and
contribution pages, mobile flags. The `lookup` NULL-count rule is skipped because its reasoning is doubtful:
in SQL, `NULL OR TRUE` is still true.

## 4. `db/models.py`

`git apply --check` fails at the first hunk. Our `SuttaInfo` keeps the `is_*` group and `sc_vagga_link` at lines
1009-1043, not where upstream has them. Do not use a 3-way merge: it duplicates `sc_vagga_link`.

Insert by anchor, copying upstream text exactly:

- `epitaka_code`, `epitaka_link`, `epitaka_web_link` before `sc_vagga_link` (line 1042, after `is_pannasaka`).
- `sc_now_link` before `dhamma_gift` (line 797).

Simulated on a scratch copy: 37 lines added, ruff check and format clean, every upstream `SuttaInfo` member present.
No schema change. The upstream webapp and GoldenDict headword templates use these properties, so this must land with
or before those areas. After the pull, run `tests/db/test_sutta_info.py` and `tests/db/test_sutta_info_epitaka_link.py`.

Two older differences from upstream, not in range:

- `sutta_info_count` is an old version. Upstream (32fc257bb) splits `dpd_sutta_var` on `;`, returns 0 without a session
  and counts `DpdHeadword`. Ours raises, and queries `SuttaInfo` filtered on `DpdHeadword`. Nothing local calls it.
- `tbw` reads `dictionary/link_url` from config. It looks deliberate, but the registry entry does not list it.

## 5. `tools/paths.py`

- New: `docs_missing_words_md_path`, `docs_missing_words_pdf_path`, `variants_js_path`. No local file uses them, so do
  not copy them (1 June ruling). If exporters or webapp ports the variants JS to an RU/SBS surface, that area adds it.
- Removed: 12 `cone_*`, `cpd_*` and `extract_cone_tsv_path` attributes. `paths_ru.py` and `paths_dps.py` never had them.
  Users at HEAD are only `exporter/mobile/mobile_exporter.py` (its target version no longer uses them) and the
  deleted `extract_cone.py`.

## 6. Abbreviations

Upstream changes 7 rows, all in Pāḷi spelling or English, so the Russian meaning needs no change except in `DHPa`.

| Row | Upstream change | `reference_ru` now | RU action |
|---|---|---|---|
| `3` | "genders" | done | none |
| `1st` | "nom pl" | done | none |
| `ANt` | Tīkā to Ṭīkā | old | meaning `Aṅguttara Nikāya Ṭīkā`; RU stays `Ангуттара Никая Подкомментарий` |
| `DHPa` | trailing comma removed | old | meaning `Dhammapada Aṭṭhakathā`; RU: see below |
| `MN` | Majjhimā to Majjhima | old | meaning `Majjhima Nikāya`; RU stays `Мадджхима Никая` |
| `MNa` | Majjhimā to Majjhima | old | meaning `Majjhima Nikāya Aṭṭhakathā, Papañcasūdanī`; RU stays `Мадджхима Никая Комментарий` |
| `VMVt` | Tīkā to Ṭīkā | old | meaning `Vimativinodanī Ṭīkā, Vinaya sub-commentary`; RU stays `Вимативинодани Подкомментарий` |

- `DHPa` RU text is `Дхаммапада Подкомментарий` (sub-commentary). An Aṭṭhakathā is a commentary, and `MNa` uses
  `Комментарий`. Proposed: `Дхаммапада Комментарий`. The owner picks Russian wording.
- **Broken now, not caused by upstream:** the last row, `YAM`, lost its trailing tabs in `ecdf657a0` (2026-11-17), in
  both files. `help_abbrev_add_to_lookup_ru.py` reads column 5 and raises `IndexError: list index out of range`
  (reproduced by calling only its TSV reader, with no database session). `generate_components.sh` runs that script.
  The pull repairs the English file. The RU row must become `"YAM"`, `"Yamakapāḷi"` and five empty fields.
- The pull drops two owner fixes in the English file: `in comps` ("compoun" again) and `interr` ("who? how? perhaps?
  how many?" again). Settled by July D9: overwrite, and suggest an upstream PR. The RU file keeps both fixes.
  `docs/abbreviations.md` and its test fixture follow upstream.

## 7. `mkdocs_ru.yaml` (queue for the Docs Track)

- `site_url: https://devamitta.github.io/dpd.rus/`, a Russian `site_description`, and `site_author`.
- Nav: `webapp/database_query.md`; integrations `collated_tipitaka`, `paliverse`, `sutta_central_express`,
  `sutta_central_now`; `missing_words.md`; `pali_resources.md`. Add each only when its `docs_rus/` page exists.
- Upstream drops Pāḷi Notes from the nav. The RU nav has "Язык Пали": owner's choice in the Docs Track.
- `extra_css: stylesheets/pali_resources.css`, `extra_javascript: javascripts/pali_resources.js`, `md_in_html`. Copy the
  CSS and JS files into `docs_rus/`, and the `docs/stylesheets/extra.css` additions (the two files are identical now).
- The `sitemap.xml` override works only through `custom_dir`, which `mkdocs_ru.yaml` does not set. Optional.
- `missing_words.md` is regenerated monthly from the database: suggest the no-translate redirect.

## 8. `docs/pics` deletions: the RU site does not break

`docs_rus/pics/` holds its own tracked copies (439 files, no symlinks). All 76 deleted pictures exist there, and the
RU site builds from `docs_rus`.

**Broken references: 0.** A search of tracked text files outside `docs/`, `kamma/` and `conductor/` found 49 references
to these names, by relative path or URL. All are in `docs_rus/**/*.md` and resolve to `docs_rus/pics/`.

Acknowledge all 76 as blockers; deletion is safe. Each has a replacement pair in the target tree, `<stem>_light<ext>`
and `<stem>_dark<ext>` (checked for all 76). When the Docs Track refreshes a page, it copies the pair into
`docs_rus/pics/` and replaces the line with two:

```
![alt](../pics/dir/name_dark.png#only-dark)
![alt](../pics/dir/name_light.png#only-light)
```

RU pages with these references: features/frequency (6), features/grammardict (2), feedback/add_missing_word (1),
feedback/bug_report (1), feedback/correct_mistake (2), install/browser_extension (2), integrations/sutta_central (3),
integrations/tpr (3), webapp/cst_bold_def (7), webapp/dictionary_display (7), webapp/index (1), webapp/search (1),
webapp/settings (11), webapp/summary (2).

## 9. Behaviour changes in `tools/` and `db/`, with local callers

| Change | Local callers | Result |
|---|---|---|
| `all_tipitaka_words.py`: the SC word list is now loaded (the Sya list was read twice) | none directly; upstream `db/grammar` and `db/inflections` run in our build | No code change. Some grey forms may change after a rebuild |
| `cst_sc_text_sets.py`: split into helpers, new `make_cst_jataka_text_list` | `kindle_exporter_ru`, `tbw_exporter_ru`, `sutta_central_exporter_ru`, `list_of_words_from_txt` | Existing signatures unchanged |
| `css_manager.py`: "generated file" header in webapp `dpd.css` | `webapp/main_ru.py`, `goldendict/data_classes_dps.py`, `deconstructor_exporter_ru` | API unchanged. `main_ru` calls `update_webapp_css()` on start, so it writes the header too |
| `search_deadline.py`: regex cache 4 to 16 | `webapp/main_ru.py` | None |
| `cst_source/parsers/misc.py`: `KVA` to `KVa` | `gui2/dps_example_field.py`, through the package | New examples get `KVa`. The live db has 4 headwords with `KVA` (66540, 89621, 90085, 90123); the target TSVs have none, so a rebuild fixes them |
| `docs_changelog_and_release_notes.py`, `uposatha_day.py/.ini` | `paths_ru`/`paths_dps` hold only the ini path | None. 2027 dates added |
| `root_matrix.py`: bold words | `family_root_ru.py` notes it as shared | No shadow; new HTML after a rebuild |
| `generate_inflection_tables.py`: new `make_inflection_table()` | no local importer | See gui2 for its preview use |

Structural refactor check for shadows in this area: none found.

## 10. Tests

- 1 deletion: `tests/tools/test_fast_api_utils.py`. 30 modified, the rest added.
- `tests/gui2/test_main.py` has the DPS edits (`"DPS"` in `TAB_LABELS`; DPS shown after Pass2Add). The pull overwrites
  them; gui2 must re-apply them, as the `gui2/main.py` registry entry says.
- Unregistered local tests that import symbols changed in this area: none found that need an edit.

## 11. Submodules (excluded from commits)

- Pointers changed upstream: `bw2` 1086aaafe, `fdg_dpd` cb9afec1a, `other-dictionaries` 0053679a4, `sc-data` 6fc5f6319.
- `.gitmodules` at the target lists both `fdg_dpd` and `other-dictionaries`, and is identical to ours.
- `fdg_dpd` there is `dhammagift/dictPlugin`, not `o28o/dictPlugin`. The dead address is only in this clone's
  `.git/config` and the submodule's own remote. Fix: `git submodule sync resources/fdg_dpd` (needs owner approval).
- The target commits of these two are not in the local submodule clones. Whether the remotes hold them was not checked.
- `other-dictionaries` has uncommitted local edits (at least the abt, bold_def, cone and dppn scripts). Do not update it blindly.

## 12. `unregistered_local_paths` (87)

| Group | Count | Proposal |
|---|---|---|
| `docs/pics/**` | 74 | Not fork files: upstream pictures deleted in range. No registry entry |
| `gui2/data/*_deva.json` | 3 | Area gui2 |
| `misc/pat-bi/` | 4 | Add `"misc/pat-bi/"` to `unique_paths` |
| `scripts/ru_cognate/` | 4 | Add `"scripts/ru_cognate/"` to `unique_paths` |
| `shared_data/ru_cognate/` | 2 | Add `"shared_data/ru_cognate/"` to `unique_paths` |

Cause of the 74: `get_upstream_ever_added_paths()` in `prep_analyzer.py` runs `git log` with rename detection, so files
upstream renamed from `mkdocs/` to `docs/` never count as added. With `--no-renames` all 74 are recognised (tested).
