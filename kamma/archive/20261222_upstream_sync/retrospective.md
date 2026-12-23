# Retrospective — Upstream Sync ee38f7a8..8dd95f5c

## Landed
- DPS tab: preview before saving with the SBS page (`gui2/dps_preview.py`), replacing November D10.
- GUI no longer starts the webapp, as upstream since `6cfeac4dd`. `tools/fast_api_utils_dps.py` archived.
- `stage1.py`: `git fetch --no-recurse-submodules`, so dead submodule remotes cannot fail Stage 1.
- `prep_analyzer.py`: `--no-renames` in `get_upstream_ever_added_paths()`, against false
  `unregistered_local_paths`. Effect on a real prep run not measured yet.
- `uv.lock` added to `no_sync_files`.
- `tests/test_shadow_parity.py` now collects `async def`. It found one gap, a registered skip
  (`dps_meaning_field.py` focus and blur handlers), now whitelisted.
- `scripts/change_in_db/apply_all_additions.py` and `apply_all_corrections.py`: read the bare id from the entry,
  because gui2 keys are `{username}_{id}`. Tests added.
- `scripts/rus_exporter/set_config.py`: `make_variants` is now "yes". Reason not recorded in the handoff.

## Promote
Applied now:
- `.claude/agents/sync-pro.md`: probe on a copy of `dpd.db`. Covers the `root_matrix` incident and the
  `main_ru.py` import that opens the live db.
- `guide.md` § Stage 3 gotchas: `unique_paths` only blocks deletion; the smoke test rewrites tracked files;
  count files after staging.
- `decision_history.md`: name old rulings that keep a fork screen different from upstream.

## Drop
- Docs queue lists pictures one by one (215 of 225 open items): cosmetic, and handled in bulk in the Docs session.
- `sqlite3 -readonly` fails without the WAL side files: a shell detail, workaround `file:dpd.db?immutable=1`.
- The command hook blocks shell text with a bare test-runner name: local hook behaviour, not the sync's.

## Sync figures

| Figure | This sync |
|---|---|
| Upstream commits / files changed | 150 / 584 files in the Sync commit |
| Sessions (main / close / docs), and why any were extra | 1 / more than 1, exact number not recorded: Stage 4 stayed open for testing across sessions / docs not started |
| Commits | 4 with Close (Backup, Pre-pull, Sync, Close) |
| `sync-pro` / `sync-fast` dispatches; any that could not be resumed | 4 / 2; none |
| Decisions: `DECIDED` / `RESOLVED` | not recorded / 8 |
| `DECIDED` items the user objected to | 1: DPS preview, carried over from November D10 |
| Questions the user found unnecessary | not recorded |
| Problems found in manual testing | 1 recorded: DPS preview differed from Pass2Add. Whether the `apply_all_*` and `make_variants` changes came from testing is not recorded |
| Token use or cost, if shown | not recorded |

## Open after finalize
- Docs session: 225 unchecked items in `docs_translation_queue.md`.
- Upstream PR draft for two `abbreviations.tsv` typos: end of `area_plans/infra.md`, not opened.
- After a search on `/sbs` the address becomes the RU page: sasanarakkha/dpd-db-sbs#59.
