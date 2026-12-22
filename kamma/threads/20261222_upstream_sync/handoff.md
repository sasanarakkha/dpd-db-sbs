# Handoff: Upstream Sync 2026-12-22

## Status

- **Stage:** 3 (Execution). Plan approved 2026-12-23. Pre-pull commit landed.
- **Range:** `ee38f7a84781d8758ce0633822e8660ec31169d9` → `8dd95f5c096465faea2bcfb9121b76b18268f52c`
  (150 commits, 473 files).
- **Commits landed:** Backup commit `9ee551261`.
- **Pre-pull commit holds:** registry changes, 5 settled November no-ops added to
  `reviewed_shadow_noops.json`, "Pending" section removed from `decision_history.md`, docs queue
  filled by prep, this thread.
- **Areas dispatched (analyse):** webapp, exporters, gui2, infra. Findings go to `findings/<area>.md`.

- **Findings in:** all four areas. All four `area_plans/` written; plan approved. Next: pull, then infra → webapp → exporters → gui2.

## Open decisions, failures, repeated mistakes

- **INCIDENT (2026-12-22 16:16 UTC):** the exporters agent wrote to the live `dpd.db` during
  read-only analysis by calling `generate_root_matrix()`, which commits. 739 of 753
  `dpd_roots.root_matrix` values now hold upstream's HTML. Checked: headwords untouched, quick_check
  ok. Nothing reverted. User must choose: leave (recommended) or restore.
- All DISCUSS items answered by the user on 2026-12-23; see `dynamic_plan.md`. root_matrix values stay.
- Blockers: `tools/fast_api_utils.py` (deleted upstream), `gui2/data/pass1_auto_dhpa.json`, and 76
  `docs/pics/` deletions.
- Discuss paths: `.gitignore`, `AGENTS.md`, `db/models.py`, `gui2/main.py`.

## Running counts

- Sessions: 1. Commits: 2. Dispatches: 4 sync-pro (resumed for plans). Questions asked: 9.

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

## Next session

- **Model:** ADVANCED (Opus)
- **User action required first:** none. If `execute_sync_done.json` is missing, run the pull;
  otherwise continue the area plans in `dynamic_plan.md` order by their item marks.
- **Start prompt:** `/update-upstream`
