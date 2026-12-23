# Handoff: Upstream Sync 2026-12-22

## Status

- **Stage:** 4 CLOSED on 2026-12-23. The user confirmed that all manual testing is finished. Thread archived.
- **Range:** `ee38f7a84781d8758ce0633822e8660ec31169d9` → `8dd95f5c096465faea2bcfb9121b76b18268f52c`.
- **Commits landed:** Backup `9ee551261`, Pre-pull `a60d0c182`, Sync `29aa333ba`, Close (`#sync: accept 8dd95f5c`).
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
- **Not part of this sync:** after a search on `/sbs` the address becomes the RU page (old behaviour).
  Issue sasanarakkha/dpd-db-sbs#59.

## Stage 4 record

1. Done: shadow check clean against `29aa333ba`, two ledger entries added.
2. Done, confirmed by the user 2026-12-23. Manual checks: `area_plans/webapp.md` "Stage 4, by hand", `area_plans/gui2.md` "For the user to
   check in Stage 4", and the ePitaka and SC Now links in GoldenDict (RU and SBS).
3. Done: the owner reversed November D10 on 2026-12-23. The DPS tab now previews before saving:
   `gui2/dps_preview.py` (new), `gui2/dps_view.py`, `tests/gui2/test_dps_preview.py` (new),
   `tests/gui2/test_dps_view.py`, registry, decision history. Checked by the user in the GUI.
   The GUI no longer starts the webapp; `tools/fast_api_utils_dps.py` is in `archive/dps/tools/`.
4. Done: retrospective, `finalize_accepted_sync.py`, archive. The Close commit also holds the `apply_all_*` id fix
   and `make_variants` = "yes" in `scripts/rus_exporter/set_config.py`, both approved by the user.

## Running counts

- Sessions: main 1, close more than 1 (not recorded exactly). Commits: 4 with Close. Dispatches: 4 sync-pro (each resumed for plan and edits), 2 sync-fast.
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
- The Sync commit title says 569 files, but it holds 584: `git status --short` counts a new folder as one
  entry. Count with `git diff --cached --name-only` after staging.

## Next session

- **Model:** ADVANCED (Opus)
- **First:** Docs Translation Track: 225 unchecked items in `kamma/upstream_sync/docs_translation_queue.md`.
- **Not ours:** `gui2/data/dps_history.json` and `gui2/data/corrections_deva.json` change while the user works in the GUI.
- **Start prompt:** `/update-upstream`
