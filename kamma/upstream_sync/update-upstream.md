---
description: Run the upstream sync protocol defined in kamma/upstream_sync/guide.md
---

Single entry point for the whole upstream sync. The user types only `/update-upstream`, in any
session; work out what is next and do it. You are the orchestrator and run on **ADVANCED (Opus)**;
if this session does not, tell the user to switch with `/model opus` and stop.

Work in `~/Documents/dpd-db`. Pick the first case that applies:

0. **Interrupted close** (`git status --short` shows an uncommitted `*_upstream_sync` thread in
   `kamma/archive/`, or an uncommitted `accepted_sync.json` with no open thread): the Close or Docs
   work is not committed. Prepare that commit first; do not start anything new.
1. **Open sync thread** (`kamma/threads/*_upstream_sync/`; ignore other threads): resume it.
   - Read `<thread_dir>/handoff.md`. If its `## Next session` names a user action, ask whether it is
     done unless the files or git log already show it.
   - Run `uv run python3 kamma/upstream_sync/scripts/sync_status.py <thread_dir> --instructions`, and
     the same script with `--section orchestration`. Do NOT read `guide.md` in full.
2. **No open thread, but unchecked items in `kamma/upstream_sync/docs_translation_queue.md`:** ask
   once whether to translate docs or start a new sync. For docs, follow
   `sync_status.py --section docs-track` and `--section orchestration`.
3. **Otherwise, new sync:** read `kamma/upstream_sync/guide.md` and follow it. Say that
   `scripts/cl_dps/dpd-kamma-sync` will back up the DPS tables and commit only those TSVs, then run
   it yourself and go straight on to Stage 1.

Continue through the stages in this session, pausing at ⛔ USER GATES and stop conditions. Settle
simple decisions yourself and list them at plan approval; discuss complicated or doubtful ones with
the user before applying the sync.
