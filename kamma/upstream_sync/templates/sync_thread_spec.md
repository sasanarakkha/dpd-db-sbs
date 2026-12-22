# Spec: Upstream Sync <DATE>

## Goal

Port all upstream changes from `digitalpalidictionary/dpd-db` to this fork while preserving Russian,
SBS, DPS, and Tamil localized additions.

## Upstream Diff Range

- **From**: `<FILL: last accepted upstream SHA from accepted_sync.json>`
- **To**: `upstream/main` at `<DATE>`

## Success Criteria

- `kamma/upstream_sync/accepted_sync.json` was reviewed and used as the starting sync point.
- Stage 1 produced both `prep_report.md` and `prep_manifest.json`.
- `handoff.md` was updated at every user gate and before every restart.
- `sync-fast` did only literal edits and approved translation; analysis, difficult edits and acceptance stayed on ADVANCED.
- Only one agent edited the working tree at a time.
- Every changed upstream file was reviewed against `registry.json` and classified in `dynamic_plan.md`.
- Any changed upstream source with no shadow edit is either ported before sync or recorded with an exact reviewed no-op in `kamma/upstream_sync/reviewed_shadow_noops.json`.
- All changed `modified_upstream_files` have an explicit PORT, DISCUSS, or PRESERVE decision.
- All shadow files whose upstream source changed have an explicit plan item or documented no-op reason.
- All inspired files whose upstream source changed have an explicit backport decision or documented skip reason.
- All docs parity changes are handled through `docs_translation_plan.md`.
- All automated sync tests pass.
- User manually verified GoldenDict/webapp output and confirmed correct.
- `retrospective.md` was written and any `promote` items were promoted to `archive_improvements.md`.
- Commit messages were prepared and presented for manual execution; no autonomous commit, pull, or push was performed.

For the Iron Rule, sessions, models, handoff and dispatch rules,
see **[guide.md](../guide.md)**.

## Commit Gates

| Commit | When | Message |
|---|---|---|
| Pre-pull commit | After plan approval, before the pull | `#sync: pre-pull registry and plan <DATE>` |
| Sync commit | After Stage 3 verification | `#sync: upstream pull <from>..<to>, <N> files, YYYY-MM-DD` |
| Close commit | After Stage 4 acceptance and finalize | `#sync: accept <to>` |
| Docs commit | After the Docs session, if docs changed | `#docs: translate/update docs_rus/ for sync <from>..<to>` |

Each gate requires explicit user approval before manual commit execution.

Every commit message must end with the footer `Refs sasanarakkha/dpd-db-sbs#51` (see guide.md § Commits).

## Key References

| File | Purpose |
|---|---|
| `kamma/upstream_sync/guide.md` | Canonical 4-stage workflow + async Docs Translation Track |
| `kamma/upstream_sync/registry.json` | What to sync, what to skip, what to discuss |
| `kamma/upstream_sync/accepted_sync.json` | Last accepted upstream sync state |
| `kamma/upstream_sync/archive_improvements.md` | Accumulated lessons from past runs |
| `<thread_dir>/handoff.md` | Fresh-session resume source of truth |
| `<thread_dir>/prep_report.md` | Factual diff of upstream changes |
| `<thread_dir>/prep_manifest.json` | Machine-readable upstream range and path mapping |
| `<thread_dir>/dynamic_plan.md` | Index of decisions, area order and agent assignments |
| `<thread_dir>/findings/`, `<thread_dir>/area_plans/` | Per-area analysis and executable plans |
| `<thread_dir>/docs_translation_plan.md` | Docs translation plan |
