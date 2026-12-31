> **Not approved:** confirm with the user before you start.

# Leftovers from the sync audit fixes

From thread `20261225_sync_audit_fixes` (archived). Issue: sasanarakkha/dpd-db-sbs#51 (open).

1. **Command file not in git.** `~/.claude/commands/update-upstream.md` lives outside the repo, so it has no history.
   Confidence: high (recorded in the audit plan, not checked again).
2. **Sync thread `plan.md` is long.** `kamma/upstream_sync/templates/sync_thread_plan.md` repeats the guide. Wait for
   the five-sync review. Confidence: medium that shortening is worth the test changes.
3. **Wrong target path.** `build_mapped_action()` in `prep_analyzer.py` maps to a derived file that may not exist, for
   example a renamed shadow. Confidence: medium (from the audit, not reproduced at finalize).
4. **Not proven by a real sync:** the new fetch in `execute_sync.py`, `sync-pro` following the read-only database rule,
   and the new pin-check steps in the guide. Confidence: high that they are untested; no known fault.

## Added 2026-12-31

5. **Overwrite warning after the next sync** (from `20261228_fork_ci_checks_leftovers`, issue sasanarakkha/dpd-db-sbs#63).
   The Stage 1 step listed 15 `gui2` files. The list should be empty after the next sync, and Stage 1 as a whole has not
   run with the new step.
6. **Outdated Russian pages** (D8 of `20261231_fork_cleanup`, issue sasanarakkha/dpd-db-sbs#64). 14 pages in `docs_rus` are
   older than a later change to the English page. The largest: features, Dhamma Gift, Kindle, build_db, abbreviations.
   Reported by an audit agent, not read again.
