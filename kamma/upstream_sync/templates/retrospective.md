# Retrospective — Upstream Sync <from>..<to>

Copy this file to `<thread_dir>/retrospective.md` and fill in the three buckets before
running `finalize_accepted_sync.py`. A missing `retrospective.md` is a hard gate.

---

## Landed
*Issues fixed in code during this sync. Already in the repo.*

<!-- Example:
- CE-3 rename propagation fixed: added `propagate_upstream_deletions` to execute_sync.py.
-->


## Promote
*Patterns worth turning into guide rules, validators, or archive entries. Do it NOW: an item is done only when its change is applied, or it is in `archive_improvements.md` AND a follow-up thread exists in `kamma/drafts/` named under "Open after finalize". An item that only waits for the next sync goes into `kamma/upstream_sync/next_sync.md` instead, and nowhere else.*

<!-- Example:
- Add a Stage 3 gotcha: SBS files may need explicit `from tools.utils import …`.
-->


## Drop
*Genuine one-offs that do not warrant a process change. State the reason.*

<!-- Example:
- Merge conflict in exporter/goldendict/data_classes.py: upstream added a field we already
  had locally. One-time collision, no recurring risk.
-->


## Sync figures
*Copy facts from `handoff.md`, `dynamic_plan.md` and `git log`. Write "not recorded" rather than guess.*

| Figure | This sync |
|---|---|
| Upstream commits / files changed (`git`) | |
| Sessions (main / close / docs), and why any were extra (`handoff.md`) | |
| Commits (`git log`) | |
| `sync-pro` / `sync-fast` dispatches; any that could not be resumed (`handoff.md`) | |
| Questions asked (`handoff.md`) | |
| `DECIDED` items the user objected to | |
| Problems found in manual testing | |
| Problems found since the previous sync closed: fixes in `git log`, failed release runs | |
