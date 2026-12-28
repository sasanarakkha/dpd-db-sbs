# Plan: Upstream Sync <DATE>

> Follow `kamma/upstream_sync/guide.md`. Mark tasks `[~]` before starting, `[x]` on completion.
> The orchestrator (ADVANCED) runs every task and dispatches `sync-pro` / `sync-fast` where named.
> `uv run python3 kamma/upstream_sync/scripts/sync_status.py <thread_dir> --instructions` prints the
> current stage's guide section. Update `handoff.md` at every ⛔ USER GATE and before every restart.

---

# Main session

## Stage 1: Prep

- [ ] **1.1** `uv run python3 kamma/upstream_sync/scripts/stage1.py <thread_dir>`, which runs:
  - the shadow health check; every warning is fixed or has an exact entry in `kamma/upstream_sync/reviewed_shadow_noops.json`. If the user gives no specific reason, use: "User reviewed and confirmed this upstream change does not need to be ported to the shadow."
  - `uv run ruff check tools/ scripts/ db/ exporter/ --select F821 --extend-exclude scripts/archive,scripts/dps_archive --quiet`
  - registry validation, `git fetch upstream`, and `prep_analyzer.py` (`prep_report.md`, `prep_manifest.json`)
- [ ] **1.2** Read the verdict:
  - If `prep_manifest.json.discuss_paths` is non-empty, STOP before `execute_sync.py`.
  - If `prep_manifest.json.blocker_paths` is non-empty, STOP before `execute_sync.py`.
  - Fast path: skip Stages 2 and 3, following guide.md § Stage 1 step 4.

## Stage 2: Analysis, approval and pull

- [ ] **2.1** Group changed paths into areas and dispatch `sync-pro` (analyse), at most 5 in parallel.
- [ ] **2.2** Read `kamma/upstream_sync/decision_history.md`; settle simple decisions (`DECIDED`); ⛔ discuss complicated ones with the user (`RESOLVED`). Record all in `dynamic_plan.md`.
- [ ] **2.3** Resume each `sync-pro` (plan) to write `area_plans/<area>.md`; write the `dynamic_plan.md` index.
- [ ] **2.4** ⛔ Present the plan for approval.
- [ ] **2.5** Follow guide.md § Pull steps 1–5; ⛔ prepare the Pre-pull commit.
- [ ] **2.6** `uv run python3 kamma/upstream_sync/scripts/execute_sync.py <thread_dir>`. `execute_sync.py <thread_dir>` leaves changes unstaged by default.

## Stage 3: Execution & Verification

- [ ] **3.1** Dispatch area plans in order, one editing agent at a time.
- [ ] **3.2** Verify:
  - [ ] `uv run pytest tests/test_shadow_parity.py tests/test_shadow_cleanup.py tests/test_namespace_isolation.py tests/test_template_syntax.py -v`
  - [ ] `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`
  - [ ] `uv run python tests/smoke_test_sync.py`
  - [ ] `uv run python3 kamma/upstream_sync/scripts/check_submodule_pins.py <thread_dir>`; if a pin is missing, stop and ask the user which commit to use.
- [ ] **3.3** Orphan cleanup, template audit, and registry update.
- [ ] **3.4** ⛔ Prepare the Sync commit, run `check_submodule_pins.py <thread_dir>` again on the staged files, give the user the manual test checklist, and write the handoff.

---

# Close session

## Stage 4: Verification & After-sync

- [ ] **4.1** `uv run python3 tests/check_shadow_modifications.py`; add a ledger entry for each deliberate skip.
- [ ] **4.2** ⛔ User tests GoldenDict/webapp; fix reported issues. Wait for: `all is good, proceed`.
- [ ] **4.3** Write `retrospective.md`; apply or record every `promote` item; update `decision_history.md`; fill in the "Sync figures" table.
- [ ] **4.4** If accepted, run `uv run python3 kamma/upstream_sync/scripts/finalize_accepted_sync.py <thread_dir>`.
- [ ] **4.5** Archive the thread with `git mv`; ⛔ prepare the Close commit.

---

# Docs session (async)

Run `uv run python3 kamma/upstream_sync/scripts/sync_status.py --section docs-track` for the steps.

- [ ] `uv run python3 kamma/upstream_sync/scripts/check_docs_parity.py <thread_dir>`; write `docs_translation_plan.md`; ⛔ present it for approval.
- [ ] Dispatch `sync-fast` to translate, then review a sample.
- [ ] `uv run python3 kamma/upstream_sync/scripts/check_docs_parity.py <thread_dir> --strict`
- [ ] ⛔ Prepare the Docs commit.

Every prepared commit message ends with the footer `Refs sasanarakkha/dpd-db-sbs#51`.
