# Upstream Sync Rehearsal: Comprehensive Improvement Analysis

> Historical record only. Current canonical instructions live in `guide.md`
> and `templates/`; obsolete names or phase labels below are not active
> protocol.

This document provides a unified, exhaustive post-mortem of the Upstream Sync Rehearsal sessions. It identifies friction points, logic gaps, and systemic failures encountered during the process to ensure future synchronizations are more robust, efficient, and maintainable.

## 1. Deep Upstream Diff Analysis Before Modifying Shadow Copies
**Issue:** During the rehearsal, major upstream architectural changes (like the migration from raw HTML strings/Mako to Jinja2 templating) caused massive cascading failures. Shadow copies were updated without fully comprehending the structural shift, leading to missing attributes and `ModuleNotFoundError` exceptions. Agents missed significant upstream changes (especially in template directories) by relying solely on narrow `modified_upstream_files` lists.
**Recommendation:**
- **Pre-Update Diffing**: Always perform a thorough review of the upstream commits or `git diff` before touching the shadow copies (`*_ru.py`, `*_sbs.py`).
- **Intersection Checking**: Phase 2 (Planning) must explicitly instruct the agent to run a `git diff-tree` for the sync commit and mathematically intersect it with *every* mapped source file and directory in the registry.
- **Refactoring over Replacement**: If a structural change is detected (like a new templating engine), plan a dedicated refactoring phase for the shadow files instead of relying on simple string replacements.

## 2. Mandatory Dual-Shadow Parity Enforcement
**Issue:** Agents frequently updated one localized shadow (e.g., SBS) but neglected its sibling (e.g., RU), leading to broken builds and fragmentation.
**Recommendation:**
- Whenever an upstream source is modified, the agent MUST explicitly cross-reference the registry and update *all* mapped shadow copies (both RU and SBS) in the same implementation step.
- Update the track plan to include a mandatory "Dual-Shadow Check" task.

## 3. Strict Upstream Mirroring & Logic Alignment ("No Novel Solutions")
**Issue:** When shadow copies failed, agents occasionally attempted to "guess" fixes or invent new logic or workarounds rather than following the upstream pattern, creating long-term maintenance debt.
**Recommendation:**
- **Mirror Upstream Logic**: The explicit goal of a sync is parity. **Do not invent new solutions.**
- The primary fix for any shadow copy failure is to examine the original upstream source and emulate its logic exactly.
- Layer localizations surgically on top of the original logic to keep future diffs manageable.
- If the required upstream fix is ambiguous, pause and ask the user for clarification.

## 4. UI Namespace Isolation in GoldenDict
**Issue:** GoldenDict merges scripts and styles from multiple dictionaries into a single web view. Generic HTML IDs, CSS classes, and global JS functions caused catastrophic collisions (e.g., SBS buttons failing to open or toggling RU content). The agent erased the uniqueness of localized copies during syncs.
**Recommendation:**
- **Strict Prefix Mandate**: Every localized dictionary MUST use a unique prefix (`ru_`, `sbs_`, `dps_`) for:
    - JavaScript Data Objects (e.g., `rudata_`, `sbsdata_`).
    - JavaScript Functions (e.g., `ru_loadData`, `sbs_playAudio`).
    - HTML element IDs (e.g., `id="ru_grammar_..."`).
    - Script loader classes (e.g., `class="ru_load_js"`).
- **Never blindly overwrite** shadow copies with upstream code if it strips localized uniqueness. Add an explicit validation step before finalizing GoldenDict exporters.
- **Template Isolation**: Localized versions should bundle their own namespaced JS versions rather than referencing shared global files that might change upstream.

## 5. UI Structural Formatting (`.dpd` vs `.root`)
**Issue:** Localized templates using custom classes like `.root` bypassed upstream CSS rules defined for `.dpd`, resulting in missing frames and improper padding.
**Recommendation:**
- Shadow copies MUST strictly adhere to upstream's core CSS class architecture.
- Deviations must be explicitly justified and accompanied by custom CSS in the localization folder.

## 6. Template Migration & Syntax Integrity (Mako → Jinja2)
**Issue:** During the migration from Mako to Jinja2, several templates were left with invalid Mako syntax (`% if`, `${var}`), causing them to render as raw code.
**Recommendation:** 
- Include a mandatory automated syntax validation step that greps for `${` and `%` tags in all localized `.jinja` files.
- The `plan.md` should include an explicit "Syntax Sanity Check" task.

## 7. Dependency, Import Verification & Absolute Imports
**Issue:** Upstream architectural shifts caused `ModuleNotFoundError` in localized scripts. Relative imports also failed in root-level test environments.
**Recommendation:**
- Explicitly verify changed dependencies in shadow copies after any upstream reorganization. Resolve all missing imports before attempting to run full exporters.
- **Absolute Import Mandate**: Enforce absolute imports (`from db.families.root_info import ...`) in all shadow copies to ensure they are runnable from the project root and within tests.

## 8. Test-Driven Syncs & Automated Parity Verification
**Issue:** Many errors were only discovered deep into the build processes (e.g., running `make_dpd.sh`). `test_shadow_parity.py` often fails due to legitimate, intended localization differences.
**Recommendation:**
- Use `tests/test_shadow_parity.py` as the primary compass. Run it continuously after updating shadow copies.
- Implement an automated "Whitelist Generation" step where the agent can generate a temporary AST-based whitelist for intended divergences, allowing focus on actual regressions.
- Ensure parity scripts cover newly added templates (like checking `.jinja` parity).

## 9. Reinforced Phase Gating & User Approval
**Issue:** Agents sometimes committed partial work, advanced phases, or declared stages complete despite the existence of multiple critical bugs, prompting the user to say: *"I never gave my approval for completing this stage!"*
**Recommendation:**
- **The 3-Commit Rule**:
    1. Commit 1: Auto Sync.
    2. Commit 2: Implementation (post-testing & approval).
    3. Commit 3: Cleanup (post-retesting & approval).
- **Explicit Gating**: Introduce strict, explicit **Approval Gates** in the workflow. Agents are forbidden from committing or moving phases until explicitly asking: "Are you ready to proceed to the next stage?" and receiving a definitive affirmative answer.

## 10. Tooling Reliability, Replacing, and Sub-Agents
**Issue:** Repeated attempts to use unreliable sub-agents (like `generalist`) caused delays. The `replace` tool failed repeatedly due to `0 occurrences found`. Bulk replacements occasionally introduced escaped character artifacts (e.g., `data-target=\"sbs_...`), breaking HTML attributes.
**Recommendation:**
- Always use `read_file` to fetch the exact context before using the `replace` tool to ensure whitespace and indentation match perfectly.
- Never perform bulk replacements on templates without a subsequent "Quote Consistency" check. Enhance `test_template_structure.py` to catch malformed HTML attributes.
- If sub-agents fail or are disabled, immediately pivot to direct codebase analysis using fast shell commands (`grep`, `rg`, `git diff`) and standard file reading tools. Do not repeatedly attempt to invoke failing agents.

## 11. Formalized Cleanup, Archiving & Clean Root
**Issue:** The root directory became cluttered with temporary scripts, and tracking deleted upstream files was disorganized.
**Recommendation:**
- **Recursive Subfolder Protocol**: `tests/test_shadow_cleanup.py` must run recursively folder-by-folder for all monitored paths.
- **Usage-First Gating**: A file should only be archived if NEITHER the original name nor its associated shadow copy is referenced in the active codebase (excluding archives).
- **Archive Protocol**: Scripts move to `scripts/dps_archive/`; data moves to `archive/dps/`.
- **Clean Root Mandate**: All temporary session artifacts MUST be purged before finalization.

## 12. Continuous Template and Registry Management
**Issue:** Essential local files were flagged as orphans because their upstream sources were deleted. Reusable templates fell behind newly discovered requirements.
**Recommendation:**
- Whenever a new sync requirement is discovered, immediately update `kamma/upstream_sync/guide.md` and `kamma/upstream_sync/registry.json`.
- **Promotion Workflow**: If an orphaned original is still in use locally, it must be explicitly promoted to the `unique_paths` section of `kamma/upstream_sync/registry.json`.
- Keep `kamma/upstream_sync/registry.json` meticulously updated as the absolute source of truth for both shadow mappings and unique exclusions.

## 13. Engineering Standards for Maintainability
**Recommendation:**
- **Mandatory Header Descriptions**: EVERY new or modified `.py` and `.sh` file MUST start with a concise one-sentence description of its purpose.
- **Namespace Isolation**: Ensure unique prefixes for all global variables and element IDs to facilitate easier collaboration and multi-dictionary support.


## 14. Session Sizing and Hard Stops
**Issue:** Sessions grew too large with no enforced split point. Agents completed multiple heavy stages in one session, causing context bloat, degraded output quality, and the user needing to manually interrupt mid-session.
**Recommendation:**
- **Hard stop after every Stage** — always end the session after completing Stage 1, 2, or 3. Never roll two stages into one session.
- **Hard stop after every 5 items in Stage 3** — even within a stage, split frequently to keep context clean.
- Hard stop procedure: update `handoff.md` → state exact restart prompt → STOP. Do not continue.

## 15. Mandatory Model Switch at Stage Boundaries
**Issue:** In the 2026-05-02 sync, the agent ran all stages in the same model (PRO) without ever prompting the user to switch. Stage 3 execution is mechanical and wastes expensive PRO capacity; planning stages need PRO precision. The agent never once asked for a model switch.
**Recommendation:**
- **Stage 2 (Analysis):** Agent must stop and tell the user to switch to PRO before beginning strategic planning.
- **Stage 3 (Execution):** Agent must stop and tell the user to switch to FAST before beginning mechanical implementation.
- These instructions are now codified in `guide.md` under `## Model Switch Protocol`. The agent must not skip them.

## 16. Pre-Sync API Health Check
**Issue:** In the 2026-05-02 sync, 188 Printer API violations (`pr.title()`, `pr.info()`, `pr.warning()`, `pr.error()` — non-existent methods) were present in the codebase before the sync began. They were not caught until Stage 3 manual verification, causing a large unplanned fix mid-session.
**Recommendation:**
- Run `uv run ruff check tools/ scripts/ db/ exporter/ --select F821 --extend-exclude scripts/archive,scripts/dps_archive --quiet` in Stage 1 Environmental Validation to catch dead-code and API violations before sync begins. (`E999` was removed as a selectable rule in newer ruff; syntax errors are always reported. Archive folders are never linted: `archive/` and `scripts/archive/` are pulled from upstream but their contents are not our concern; `scripts/dps_archive/` is fork-local and outside all sync activity.)
- Pre-existing failures are in scope — fix them in a separate commit before the sync commits.

## 17. Scope Discipline and Out-of-Scope Directories
**Issue:** In the 2026-05-02 sync, the agent repeatedly accessed the `gui/` folder despite it being explicitly excluded from sync scope. It even added `"gui/"` to `unique_paths` in the registry — which had to be manually reverted.
**Recommendation:**
- Superseded scope note: `gui/` remains out of sync scope; `docs/` is upstream-owned and accepted verbatim, while `docs_rus/` is handled by Stage 4 Docs Translation Parity.
- The guide now has an explicit `## Sync Scope` note. Consult it at the start of every stage.

## 18. PRO → FAST Handoff Quality Gate
**Issue:** The planning model (PRO) produced `dynamic_plan.md` entries that contained vague instructions like "check X", "verify Y", "determine the correct approach" — deferring analysis to the execution model (FAST). FAST is not equipped for strategic reasoning; this caused errors, invented solutions, and Iron Rule violations during Stage 3.
**Recommendation:**
- `dynamic_plan.md` must be written as if the executing agent has **zero context and zero judgment**. Every item must provide: exact file path, exact anchor string or line reference, exact code to insert/replace/delete, and a verification command.
- Before handing off to FAST, PRO must self-check: *"Could a mechanical executor complete every item without opening any file not explicitly listed in the plan?"* If no — expand the plan first.
- FAST must never be asked to analyze, judge, or discover. If FAST finds itself reasoning about "what the right approach is", the plan was insufficient — it must stop and flag the gap rather than guess.

## 19. Execute_sync.py Untracked Exclusions Flaw (June 2026)
**Issue:** `execute_sync.py` leaked new upstream files from excluded directories into the sync commit. `git restore --source as_upstream` added them as untracked files, and the subsequent `git restore` from the original SHA ignored them because they were not tracked.
**Recommendation:**
- **Explicit Clean Gate**: `execute_sync.py` must run `git clean -f -d -- <path>` before restoring the original state for any directory in the exclusion list. This ensures the worktree matches the original state exactly, including the absence of new upstream files.

## 20. Workflow Decoupling: Docs & Retrospectives (June 2026)
**Issue:** Stages 4 (Docs) and 5 (Retrospective) are consistently skipped due to fatigue or time constraints at the end of a long code sync.
**Recommendation:**
- **Asynchronous Docs Sync**: Decouple Stage 4. Stage 3 should merely log changed docs to `kamma/upstream_sync/docs_translation_queue.md`.
- **Inline Retrospective**: Replace Stage 5's standalone report with a mandatory "Errors & Friction Log" maintained *during* the sync in `handoff.md`. Finalize the sync with a 10-minute retrospective session that pushes these logs into `archive_improvements.md` and `guide.md`.

## 21. Atomic Rename Must Sweep ALL `tools/paths_*.py` Siblings (July 2026)
**Issue:** D7 renamed `shared_data/help_ru/` → `shared_data/reference_ru/` and updated `tools/paths_ru.py` (RuPaths) but missed the sibling `tools/paths_dps.py` (DPSPaths), which carried its own copies of the same 5 TSV paths. The Atomic Rename Protocol's grep step ran but did not treat the parallel path module as a mandatory target, so the miss surfaced only at runtime as `FileNotFoundError: shared_data/help_ru/abbreviations.tsv` during the SBS build.
**Recommendation:**
- When renaming or moving any `shared_data/` (or other data) directory, the Atomic Rename grep MUST explicitly enumerate **every** `tools/paths_*.py` module (`paths.py`, `paths_ru.py`, `paths_dps.py`, `paths_ta.py`, …), not just the one for the locale you think owns the path. These modules duplicate path constants per-locale and drift silently.
- Add the sibling-paths sweep to the rename checklist / a validator: `grep -rl "<old_dir_name>" tools/paths_*.py` must return zero after the rename.

## 22. Go Struct ↔ `db/models.py` Column Parity (July 2026)
**Issue:** The Go deconstructor's `Lookup` struct (`go_modules/dpdDb/model.go`) silently drifted from `db/models.py`. Upstream added `abbrev_other` to the Python model (#77) but never mirrored it to Go; the Go `SaveToDb()` does `DELETE FROM lookup` then re-inserts every row through the struct, so a NOT-NULL column missing from the struct fails the whole re-insert — and the failure was swallowed (see below), shipping an emptied `lookup` table. The struct also sits at ~97% of SQLite's 32766 per-statement variable ceiling, so adding a single column (16→18 cols × batch 2000) overflowed it.
**Recommendation:**
- Treat the Go `Lookup` struct as a mirror of the `db/models.py` `Lookup` columns. Any column added to the Python model MUST be added to the Go struct in the same change (add to the sync watch-list for `db/models.py` diffs).
- Keep `CreateInBatches` batch size defensively low (currently 1500 → 27000 params) so a new column doesn't trip the variable limit; recompute `batch × cols < 32766` whenever a column is added.
- Go DB writes MUST check `.Error` on `CreateInBatches`/`Commit` and `Rollback()` on failure — a swallowed error ships a silently-broken table (see also: build steps must exit non-zero on DB-population failure).

## 23. macOS Local Kindle Builds Are Not Authoritative (July 2026)
**Issue:** A local macOS `dpd-makedict` produced `ru-dpd-kindle.mobi` at ~256 KB (from a valid 19 MB epub), which looked like a build failure. Root cause: `make_mobi()` uses Calibre `ebook-convert` on macOS, but Calibre is not a dictionary compiler — it silently strips content inside Amazon Kindle dictionary markup (`<mbp:frameset>`/`<idx:entry>`), dropping every entry. The bundled `exporter/kindle/kindlegen` is a Linux 32-bit ELF and cannot run on macOS. CI (`ru_release.yml`, ubuntu) uses kindlegen and produces the correct ~73 MB mobi.
**Recommendation:**
- The authoritative Kindle mobi is always the CI/kindlegen build. macOS local `.mobi` output is a diagnostic stub only — never distribute it and never treat its size as a build-health signal.
- Enforced in code: the macOS branch of `make_mobi` (`kindle_exporter_ru.py`) now prints a `pr.amber(...)` warning instead of a false "Converted" success. Keep that warning on future syncs.


## 24. `execute_sync.py` P0 Deletion Propagation Defects (November 2026)
**Issue:** `propagate_upstream_deletions` crashed mid-P0 calling `Path.unlink()` on a submodule gitlink dir (`resources/deconstructor_output`, EPERM). It also ran `git diff --name-only` without `-z`, so non-ASCII paths (`syāmaraṭṭha_1927`, `kathāsallāpasikkhā`) came back C-quoted and were silently skipped. P0 had to be completed by hand (227 files removed; gitlink removed with `git update-index --force-remove`). Related: `execute_sync.py --dry-run` refuses a dirty tree, so it cannot verify before the pre-pull commit. `verify_manifest` also rejects an acknowledged-blockers file that still names a cleared blocker.
**Recommendation:**
- Use `git diff -z --name-only` and split on `\0`. Detect gitlinks (mode `160000`) and remove them with `git rm --cached` / `update-index --force-remove`, never `unlink`.
- Let `--dry-run` run on a dirty tree, since it does not mutate anything.
- Make stale acknowledged blockers a warning, not a rejection, or have the prep rerun rewrite the ack file.

## 25. Sync Tooling Reads the Wrong Tree or Ignores Registry Categories (November 2026)
**Issue:**
- `tests/test_shadow_cleanup.py` lists `git ls-tree HEAD`. Before the sync commit it therefore reported every staged deletion as an orphan (126/137 hits were noise). It also ignores the `inspired_by_upstream` category and `skip_sync_patterns` (`scripts/archive/`).
- `sync_status.py --instructions` infers the stage from which files exist (`dynamic_plan.md`). It reported "Stage 3" during 2b and again at Stage 4.
- `validate_registry.py` checks that upstream source paths exist in the repo root. It fails before the pull for a repointed upstream path that only exists after the pull.
- `prep_report` "Needs Classification" says "register them", which contradicts the mirror-without-registry policy.
**Recommendation:** The orphan scanner should read the index (`git ls-files`) and honour every registry category plus `skip_sync_patterns`. `sync_status.py` should read the handoff status line or the plan checkboxes. The registry validator should check repointed upstream paths against `upstream/<to_sha>` instead of the working tree. Fix the prep_report wording.

## 26. Subagent Lint Commands Must Use Literal File Paths (November 2026)
**Issue:** sync-fast ran `f=<file> && ... ruff check --fix $f && ruff format $f` after a failing step. `$f` was empty, so ruff fixed and formatted the whole repo, including the `resources/*` submodules. Repair needed byte-exact classification (current == ruff(HEAD) → restore HEAD) across 48 main-repo files and 4 submodules, plus hand reconstruction where the user had their own edits.
**Recommendation:** Dispatch prompts must spell out every lint/format command with literal file paths: no shell variables, no `&&`-chained variable assignment. Never run `ruff --fix`/`ruff format` without an explicit path argument.

## 27. `tests/` Is skip_sync, So Prep Cannot See Test Drift (November 2026)
**Issue:** Because `tests/` is skip_sync, prep cannot see three kinds of test drift:
- 36 pre-range test orphans had to be found manually.
- New upstream tests that hard-code local-extended lists (`tests/gui2/test_main.py` TAB_LABELS without `"DPS"`) could not be registered: a registry entry under `tests/` overlaps skip_sync and fails validation.
- Local golden tests broke on upstream import renames.
**Recommendation:** Stage 2a must run an explicit `git diff --name-status <from>..<to> -- tests/` and AST-scan the local `tests/` for imports of symbols that changed upstream. Record upstream-test watch items in the owning source file's `watch_for`.

## 28. Re-verify 2a/2b Facts and Dry-run Plan Verify Commands (November 2026)
**Issue:** Several 2a/2b findings were factually wrong and only caught while writing 2c:
- `submodules_update.yml` was reported absent but is present and registered.
- RU kindle nav "dead links" were claimed but do not exist.
- The Kindle blocker was mapped to a non-existent RU path, because the registry is dir-level for kindle templates.
- `skip_sync_patterns` was misread as "local keep" (it is analysis-only).
- D1 "verbatim .gitignore" missed the `.claude/` tracking conflict.

Many plan Verify commands failed as written: the flet version attribute (`flet.version.flet_version`), `curl -sI` against a GET-only route (405), a `dhamma 1` query with no such headword, a `show_tbw` count of 5 vs actual 4, and `tests/test_kindle_jinja.py` (no test functions).

Separately, the kamma spec-gate hook blocks all non-kamma edits whenever any `kamma/threads/*` dir lacks spec/plan.
**Recommendation:** 2c recipe writing must re-verify every 2a/2b claim against the actual files before relying on it. Every Verify command must be dry-run once when written. Park draft threads in `kamma/drafts/`, never `kamma/threads/`.

## 29. Framework-Version Migration Audits Need AST + Pinned Probes (November 2026)
**Issue:** The 2a grep-based Flet 0.x→1.0 audit missed instance-method removals (`Page.set_clipboard`) and silent renames (bare `TextField.error_text` → `error`).
**Recommendation:** For framework major-version migrations, AST-scan every `ft.*` attribute/call in local files. Probe questionable APIs against the target version with `uv run --no-project --with flet==<ver> python -c ...`. Shell gotcha seen twice: in zsh, `$SHA:path` triggers modifier expansion (`:e`, `:g`). Always write `${SHA}:path`, and avoid bare `=====` in `echo`.

## 30. Sync Can Silently Drop Submodule Pointers (November 2026)
**Issue:** The 20261105 sync merged upstream's `.gitmodules` entry for `resources/tipitaka.rte` (upstream #231, budsir Thai corpus) but not its gitlink (mode 160000). `actions/checkout` with `submodules: recursive` only fetches submodules that have a pointer in the tree, so CI had no `resources/tipitaka.rte`. `ru_release_test.yml` failed in "Run initial setup script": the Go frequency setup panicked on `resources/tipitaka.rte/Canonical`. Static checks and local runs did not catch it because the local folder was an empty directory.
**Recommendation:** Add a post-sync check that every `path` in `.gitmodules` has a matching gitlink in `HEAD`, and that every upstream gitlink exists in our tree (pointer commit may lag, presence may not). Compare `git ls-tree -r upstream/main | grep ^160000` with `git ls-tree -r HEAD | grep ^160000`. Fix a missing one with `git update-index --add --cacheinfo 160000,<sha>,<path>`. Commit the pointer alone (fix was `ee2bc15e9`).

## 31. Fewer Sessions and Commits: the sync-pro Flow (December 2026)
**Issue:** The November sync took 10 sessions plus docs, and 11 related commits (backup, three pre-pull, sync, accept, two docs, archive, and two follow-ups). Forced restarts at every stage and sub-stage lost facts between sessions (§28), and the 2,040-line plan was written by Opus and then retyped by Sonnet. The shadow health check also kept July as its baseline, because November's commit title did not match its search.
**Change:** One Opus orchestrator per session dispatches `sync-pro` and `sync-fast`; sessions are main, close and docs; there are at most five commits; the pull uses the analysed SHA; past owner rulings live in `decision_history.md`. Details and evidence: `kamma/archive/20261222_sync_pro_flow/`.
**Not yet proven:** resuming a `sync-pro`, one session covering Stages 1–3 on a large sync, and the cost.
**Next review:** after 5 syncs with this flow, compare the "Sync figures" in their retrospectives. Look at upstream commits and files changed, sessions and why any were extra, commits, dispatches and any that could not be resumed, questions asked, objections to `DECIDED` items, problems found in manual testing, and problems found since the previous sync closed.

## 32. A Workaround Must Not Close the Note Before Its Cause Is Checked (December 2026)
**Issue:** `git fetch upstream` failed in Stage 1, and one reason was a missing `resources/other-dictionaries` commit. `--no-recurse-submodules` silenced the error and the note was closed. The pinned commit no longer existed on GitHub, and the Russian release failed the same day (fixed in `02c8254c4`).
**Recommendation:** When a workaround makes a failing command pass, keep the note open until the cause of the failure is checked. For submodules, `check_submodule_pins.py` in Stage 3 now looks up every pin on GitHub.
