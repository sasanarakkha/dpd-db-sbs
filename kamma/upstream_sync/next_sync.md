# Waiting for the next sync

The only place for work that waits for the next upstream sync or for the five-sync review; do not copy it anywhere else.
`guide.md` Stage 1 reads this file. Stage 4 deletes each finished item (its result goes into the retrospective), leaves
the unfinished ones and adds new checks.

## Check in the next sync

- **New sync steps, not proven by a real sync** (from thread `20261225_sync_audit_fixes`, issue
  sasanarakkha/dpd-db-sbs#51): watch the new fetch in `execute_sync.py`, the database probes of `sync-pro` (does it follow
  the read-only database rule?), the two `check_submodule_pins.py` runs of Stage 3 and the `"target_exists": false`
  flag in `prep_manifest.json`. No known fault.
  → verify: each is noted in that sync's retrospective.
- **sync-pro flow, not yet proven:** resuming a `sync-pro`, one session covering Stages 1–3 on a large sync, and the cost.
  → verify: each is noted in that sync's retrospective, if the sync gave a chance to see it.
- **Stage 1 and the overwrite warning** (issue sasanarakkha/dpd-db-sbs#63): the Stage 1 overwrite warning listed 15
  `gui2` files, and Stage 1 as a whole has not run with this new step.
  → verify: Stage 1 continues, the overwrite warning is empty when it runs after `finalize_accepted_sync.py` (before
  that it still compares with the old baseline), and the result is noted in that sync's retrospective.
- **Russian release** (`ru_release.yml`): check that the disk cleanup step is green (sasanarakkha/dpd-db-sbs#63), and that
  `ru-dpd-goldendict.zip` holds `ru-dpd-deconstructor2`; that the three DPD + locale export steps are green, and
  `dpd+rus-goldendict.zip` shows Russian meanings.
- **Database rebuild:** run `scripts/cl_dps/dpd-build-db` and answer "y" to the backup question (deletes the 2,121 empty
  SBS rows); then `uv run python scripts/change_in_db/delete_empty_sbs_rows.py --dry-run` must report 0, and sasanarakkha/dpd-db-sbs#61 can be
  closed if nothing else in it is open.
- **Server update** (sasanarakkha/dpd-db-sbs#65): SBS searches fail from the `git pull` until the restart at the end of `update-dpd-sbs.sh`.
  Check that the script reached "DONE", then search `dhamma` on the SBS page.

## Decide at the five-sync review

`guide.md` Stage 4 says when to suggest the review. Background: `archive_improvements.md` §31.

- **The sync-pro flow itself:** after 5 syncs with this flow, compare the "Sync figures" in their retrospectives. Look at
  upstream commits and files changed, sessions and why any were extra, commits, dispatches and any that could not be
  resumed, questions asked, objections to `DECIDED` items, problems found in manual testing, and problems found since the
  previous sync closed.
- **Shorter sync thread `plan.md` template:** `templates/sync_thread_plan.md` repeats the guide. Decide whether to shorten
  it (medium confidence that this is worth the test changes). `plan.md` must still exist for the spec-gate hook, and
  `tests/test_upstream_sync_docs_policy.py` reads the template.
  → verify: `uv run pytest tests/test_upstream_sync_docs_policy.py -v` passes.
