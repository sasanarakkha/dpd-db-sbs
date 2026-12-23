# Handoff: Upstream Sync 2026-12-22

## Status

- **Stage:** 4 (Verification). Stage 3 done; Sync commit landed.
- **Range:** `ee38f7a84781d8758ce0633822e8660ec31169d9` → `8dd95f5c096465faea2bcfb9121b76b18268f52c`.
- **Commits landed:** Backup `9ee551261`, Pre-pull `a60d0c182`, Sync (see `git log`).
- **Checks at the end of Stage 3:** sync tests 250 passed, 1 skipped; registry valid; smoke test 25/25;
  ruff, format and pyright clean. No orphan templates, no missing submodule pointer.

## Open decisions, failures, repeated mistakes

- **INCIDENT (2026-12-22 16:16 UTC):** an analysis agent wrote upstream's `root_matrix` HTML to 739 rows of
  the live `dpd.db`. The user chose to leave it.
- **Known test failures, accepted:**
  - `test_sutta_info_tbw_range_code_has_no_hyphen_in_book_folder`: the owner's own `link_url`.
  - `tests/tools/test_docs_changelog_and_release_notes.py::test_get_root_data`: upstream's stub lacks the
    fork's `root_ru_meaning` columns. Same cause existed before the pull.
  - 4 in `tests/scripts/server_contrib/` (`test_add_contributor` 1, `test_contrib_pull` 3): macOS rsync,
    group and file name rules; the fork does not run that server.
  - 4 in `tests/exporter/webapp/test_variant_webapp.py`: `lookup.variant` is empty until
    `db/variants/main.py` runs.
- **Upstream PR draft** for two `abbreviations.tsv` typos: end of `area_plans/infra.md`; not opened.
- **Reported, not fixed:** after a search on `/sbs` the address becomes the RU page (old behaviour).

## Stage 4 to do

1. Run `check_shadow_modifications.py`; add ledger entries for deliberate skips with the Sync commit's SHA.
   Text for `exporter/goldendict/javascript/` is in `area_plans/exporters.md`.
2. User's manual checks: `area_plans/webapp.md` "Stage 4, by hand", `area_plans/gui2.md` "For the user to
   check in Stage 4", and the ePitaka and SC Now links in GoldenDict (RU and SBS).
3. Retrospective, `finalize_accepted_sync.py`, archive, Close commit. Then the Docs session.

## Running counts

- Sessions: 1. Commits: 3. Dispatches: 4 sync-pro (each resumed for plan and edits), 2 sync-fast.
  Questions asked: 9.

## Friction notes

(append-only; harvested into retrospective.md at Stage 4)

- `git fetch upstream` in `stage1.py` also fetches submodules. It took 2 minutes and failed on dead
  remotes (`resources/fdg_dpd` stale URL in local git config, `resources/other-dictionaries` ref missing), although
  `upstream/main` had arrived. Worked around with
  `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=fetch.recurseSubmodules GIT_CONFIG_VALUE_0=false`; Stage 1 then
  took 3 seconds. Candidate fix: `--no-recurse-submodules` in `stage1.py`.
- Exporters: `generate_root_matrix()` commits, though its name suggests it only builds HTML. Analyse
  mode should require probing on a DB copy. Candidate rule for `sync-pro.md`.
- gui2: `unique_paths` does not stop the pull from overwriting a file; it only prevents deletion.
- webapp: importing `main_ru.py` opens the live `dpd.db` writable and rewrites `static/dpd.css`. The
  agent's probe did this; no dictionary row or git content changed. Before running webapp tests in
  Stage 3, check whether they open the live DB.
- infra: docs queue lists about 180 pictures one by one; `get_upstream_ever_added_paths()` in
  `prep_analyzer.py` lacks `--no-renames`, giving 74 false `unregistered_local_paths`.
- `sqlite3 -readonly dpd.db` fails when the WAL side files are absent; use `file:dpd.db?immutable=1`.
- The command hook blocks any shell text with a bare test-runner name, even inside a heredoc.
- The parity test does not collect `async def`, so a missing async function in a shadow goes unnoticed.
- `uv.lock` is unregistered, so the pull replaced ours with upstream's although upstream had not changed
  it in range. That drops fork-only packages (`num2words`, `docopt`). Restored from HEAD. Candidate:
  add `uv.lock` to `no_sync_files`, next to the registered `pyproject.toml`.
- The smoke test rewrites tracked files (`exporter/kindle/ru_components/epub/OEBPS/`,
  `shared_data/changed_templates`); they had to be restored by hand.

## Next session

- **Model:** ADVANCED (Opus)
- **User action required first:** the Stage 4 manual checks; only "all is good, proceed" releases the gate.
- **Start prompt:** `/update-upstream`
