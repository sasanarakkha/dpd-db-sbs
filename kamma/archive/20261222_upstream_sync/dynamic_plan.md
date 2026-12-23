# Dynamic plan: index

Range `ee38f7a84781d8758ce0633822e8660ec31169d9` → `8dd95f5c096465faea2bcfb9121b76b18268f52c`

## RESOLVED (user, 2026-12-23)

1. `root_matrix` in the live `dpd.db`: leave the new values.
2. Database Query tab: pull `db_query.js` verbatim; its messages stay English. The RU form is Russian.
3. Russian wording: approved as in findings/webapp.md section 3, with two changes:
   - "Find DPD headwords by what their fields contain" → `Поиск статей DPD по их содержимому`
   - "show all N variants" → `показать 21 отличную форму` / `показать 22 отличные формы` /
     `показать 25 отличных форм` (no "все")
   - "Open in ePitaka" → `Открыть в ePitaka`; "SC Now" stays English.
4. `DHPa` in `reference_ru/abbreviations.tsv` → `Дхаммапада Комментарий`.
5. English `abbreviations.tsv`: overwrite; draft an upstream PR text for `in comps` and `interr`
   (draft only, do not open it).
6. gui2 DB tab: accept upstream's starter view.
7. `git submodule sync resources/fdg_dpd`: done.

8. Plan, Pre-pull commit and pull approved by the user on 2026-12-23. Also approved: fix
   `gui2/dps_view.py:435` (`RadioGroup.uid` is missing in Flet 1.0.1; Clear All fails with Vib/Class on).

## DECIDED

- infra: refresh `sutta_info_count` in `db/models.py` to upstream's version (unused locally; parity).
- All other `DECIDED` items in `findings/*.md`.
- `gui2/data/pass1_auto_dhpa.json`: `git rm` the old copy in the Pre-pull commit, then upstream's
  re-added version arrives as a new file. This clears the collision blocker. The local blob is
  upstream's own old version (commit `e55f4d698`), so no local work is in it.

- gui2/main.py typing-only edits: keep (AGENTS.md "touch a file = own its lint"); register them in
  `local_changes` after the edit. Upstream alone brings 24 pyright and 8 pyrefly errors.
- Known failure accepted: `test_sutta_info_tbw_range_code_has_no_hyphen_in_book_folder` (`tbw` uses the
  owner's `link_url`).
- Pre-existing failures to fix (guide § Sync Scope): `sutta_central_exporter_ru.py` parity, with Russian
  output unchanged, and 10 dead whitelist entries. Planned in `area_plans/exporters.md`.

## Agents

| Area | Plan | Agent id |
|---|---|---|
| infra | `area_plans/infra.md` | a04bbebf91de1da9e |
| webapp | `area_plans/webapp.md` | ac7fbc750ad333841 |
| exporters | `area_plans/exporters.md` | a19847ec8aedb1d0e |
| gui2 | `area_plans/gui2.md` | a8d9c9f3448587e67 |

Literal items go to one `sync-fast` per area. Do not start the webapp between webapp items 9 and 12.
Run anything importing `main.py`/`main_ru.py` with `DPD_GUI2_ROLE=contributor-server` (SQLite then
refuses writes). Do not run `tests/gui2/test_main.py` before gui2 edit 4c.

Cross-area notes: webapp must keep the fork's `config_test` import in `exporter/webapp/data_classes.py`
(exporters W7 depends on it). Run exporters SC3 alone (about 1 minute, 7 GB of memory). Only one agent
edits the shared parity WHITELIST at a time.

## Area order (Stage 3, one agent editing at a time)

infra → webapp → exporters → gui2

## Registry changes before the pull (done, registry valid)

- `modified_upstream_files`: `exporter/webapp/static/home.js` removed; `gui2/main.py` and
  `db/models.py` notes updated.
- `tools/fast_api_utils_dps.py` moved from `inspired_by_upstream` to `unique_paths`.
- `unique_paths`: `gui2/data/pass1_auto_dhpa.json` removed; three `gui2/data/*_deva.json` files,
  `misc/pat-bi/`, `scripts/ru_cognate/` and `shared_data/ru_cognate/` added.

## Pull steps, after plan approval

1. `git rm gui2/data/pass1_auto_dhpa.json`, rerun `prep_analyzer.py`, then set `discuss_paths` to `[]`.
2. `execute_sync.py <thread_dir> --dry-run`, Pre-pull commit, then `execute_sync.py <thread_dir>`.
