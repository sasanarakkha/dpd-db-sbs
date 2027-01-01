# Upstream Sync Protocol

> This is the canonical protocol for running `/update-upstream`. For per-file merge
> guidance, see `registry.json`. For accumulated lessons, see `archive_improvements.md`.

All local sync-process documentation must stay inside `kamma/upstream_sync/`. The upstream-owned
`docs/` tree is not a place for local sync-process instructions.

## Pre-Sync Entrypoint

The user starts and resumes everything with `/update-upstream`. For a new sync, the orchestrator runs
`scripts/cl_dps/dpd-kamma-sync` before Stage 1. This is the only sync-related Bash entrypoint.
It backs up DPS localization tables, commits only the backup TSV changes as `backup dps data`, and
creates the Kamma thread through `kamma/upstream_sync/scripts/init_sync_thread.py`. Everything after
that uses the Python scripts in `kamma/upstream_sync/scripts/`.

---

## Commits

Git commit/push policy is inherited from the global rules. A sync has at most five commits:

1. **Backup commit**: `backup dps data`, made by the wrapper if the data changed.
2. **Pre-pull commit**: `#sync: pre-pull registry and plan YYYY-MM-DD`. Everything prep and planning
   changed: thread files, `docs_translation_queue.md`, registry changes, no-op ledger entries and
   shadow fixes. `execute_sync.py` requires a clean tree.
3. **Sync commit**: `#sync: upstream pull <from>..<to>, <N> files, YYYY-MM-DD`. Pull and merge
   together. The title must start with `#sync: upstream `, because `check_shadow_modifications.py`
   finds its baseline that way. No other commit title may start with it.
4. **Close commit**: `#sync: accept <to>`. Test fixes, no-op ledger, retrospective,
   `accepted_sync.json`, `next_sync.md`, and the archived thread.
5. **Docs commit**: `#docs: translate/update docs_rus/ for sync <from>..<to>`.

Each commit except the Backup commit is a ⛔ USER GATE: finish the work, update `handoff.md` as if
the commit had landed, then prepare the commit message and stop. Do not
split off extra commits for manifest or handoff updates; carry them into the next one listed.

**Issue reference (MANDATORY).** Syncs are tracked in
https://github.com/sasanarakkha/dpd-db-sbs/issues/51. Every sync commit message ends with this
footer, after a blank line. Use `Refs`, never `Closes`/`Fixes`; the issue is a standing task.

```
Refs sasanarakkha/dpd-db-sbs#51
```

---

## Iron Rule

**When a shadow file breaks after sync, the ONLY permitted fix is:**
1. Open the upstream source file.
2. See exactly how upstream implements the broken functionality.
3. Copy that exact solution into the shadow.
4. Re-apply ONLY the local changes listed in `registry.json` for that file.

**FORBIDDEN:**
- Workarounds, patches, or logic not present in the upstream source.
- Alternative libraries or imports not used by upstream.
- `try/except` blocks that paper over the real issue.
- Restructuring the file differently from upstream.

**The upstream sources are correct and carefully tested.
A broken shadow always means the sync is incomplete or inaccurate — not that the source has a bug.**

---

## Orchestration

### Sessions

| Session | Covers | Ends |
|---|---|---|
| **Main** | Stages 1–3 | after the Sync commit is prepared |
| **Close** | Stage 4 | after the Close commit is prepared |
| **Docs** | Docs Translation Track | after the Docs commit is prepared |

Continue from one stage to the next in the same session. Restart early only when:
- context is heavy, failures repeat, or you are relying on memory instead of files; or
- the user will be away from a gate for a long time.

A fast-path or small sync may run Stages 1–4 in one session.

**⛔ USER GATE** means the user must act: decisions, plan approval, each commit, manual testing, and
the docs plan. State exactly what is needed and wait. A gate alone is not a reason to restart.

### Models and agents

| Tier | Model (current) | Agent | Used for |
|---|---|---|---|
| ADVANCED | Opus | orchestrator (main session) | scripted commands, user gates, index plan, registry, acceptance |
| ADVANCED | Opus | `sync-pro` | area analysis, area plans, difficult edits |
| FAST | Sonnet | `sync-fast` | literal edits, bulk translation |

This table is the single source of truth for tier → model mapping. When models are renamed, edit
this table and the `model:` line in `.claude/agents/sync-*.md`. Start every session on ADVANCED.

### Dispatch rules

- **Areas:** group changed paths into areas (webapp, goldendict, kindle, gui2, tools/db/scripts…).
  One `sync-pro` per area, at most 2 running at the same time (the global subagent limit); the next
  area starts when one finishes. Merge small areas. For a small sync use none: the
  orchestrator then does all `sync-pro` work itself (analysis, area plan, difficult edits).
- **Prompt:** give the thread directory, area, its paths, mode, and the plan file. Agents do not
  read this guide in full; point them to the sections they need.
- **Resume, don't replace:** send user decisions, follow-up plans and difficult edits to the same
  `sync-pro` (SendMessage). If it cannot be resumed, start a new one from its findings file.
- **Parallel analysis, serial edits:** analysis may run in parallel. Only one agent edits at a time,
  because all agents share one working tree.
- **File ownership:** agents write only their own `findings/` or `area_plans/` file and assigned
  source files. Only the orchestrator writes `handoff.md`, `registry.json` and `dynamic_plan.md`.
- **Keep context small:** read agents' summaries, not their full files or diffs. Verify results with
  `git diff --stat` and the checks, not with the agent's own report.

### Handoff

Update `<thread_dir>/handoff.md` at every user gate and before every restart, so a fresh session can
continue from files alone. Keep it short and current, replacing old status:
- Status: stage, what is done, which commit landed.
- Open decisions, failures, and repeated mistakes.
- Running counts for the retrospective: sessions, commits, dispatches, and questions asked. Update
  them at every gate; a new Close session adds one to the session count.
- `## Friction notes`: append-only; Stage 4 harvests them.
- `## Next session`: model, user action required first, and the start prompt, which is always
  `/update-upstream`. Anything else the next session must know goes in this file, not the prompt.

**Resume:** read `handoff.md`, then run
`uv run python3 kamma/upstream_sync/scripts/sync_status.py <thread_dir> --instructions` for the
current stage, and the same script with `--section orchestration` for these rules. Do not re-read
the whole guide.

### Working rules

- **Pre-authorized commands:** all commands in this guide (`uv run`, `rg`, `git diff`, `git log`,
  `ruff`, `pytest`). For repo searches, use `rg`. Put ad-hoc logic in `temp/<name>.py`, never inline
  `python -c "..."`, and delete it when done.
- **Shell and thread hygiene:** in zsh write `${SHA}:path`, never `$SHA:path` (modifier expansion).
  Park draft threads in `kamma/drafts/`, never `kamma/threads/` (the spec-gate hook blocks all edits
  otherwise).
- **Pre-commit hooks are inviolable.** Never use `--no-verify`; never skip, whitelist or ignore a
  hook error. Every error gets a real, behaviour-preserving fix (CLAUDE.md "Pre-commit gate").

---

## The 4-Stage Sync Workflow

### Stage 1: Prep
**Goal**: Establish a baseline, validate the environment, and identify what changed upstream.
**Runs**: the orchestrator, directly.

**First**, read `kamma/upstream_sync/next_sync.md`. Add ONE task to this thread's `plan.md`, under Stage 4: "do all checks in
`kamma/upstream_sync/next_sync.md`". Do not copy the list, but watch for its checks of Stages 1–3 on the way.

```
uv run python3 kamma/upstream_sync/scripts/stage1.py <thread_dir>
```
This chains the steps below, stopping at the first failure and printing its remediation. It exits 1
if a step fails or if `blocker_paths`/`discuss_paths` need Stage 2. It never pulls.

1. **Shadow health check** (`uv run python3 tests/check_shadow_modifications.py`), MANDATORY:
   - The output must be clean. If not, inspect the upstream diff and either fix the drifted shadow
     (it goes in the Pre-pull commit) or add an exact entry to
     `kamma/upstream_sync/reviewed_shadow_noops.json`, then rerun.
   - A no-op entry needs the exact `sync_commit`, `source`, `shadow`, full `changed_paths` list, and
     a concrete `reason`. Do not use `unique_paths` for shadow no-ops.
   - If the user confirms a no-op but gives no specific reason, use this reason exactly: "User reviewed and confirmed this upstream change does not need to be ported to the shadow."
2. **Environment**:
   - `uv run ruff check tools/ scripts/ db/ exporter/ --select F821 --extend-exclude scripts/archive --quiet`
   - Archive policy: `archive/` and `scripts/archive/` are pulled verbatim but never linted or
     analysed. Retired fork files are deleted with `git rm`; git history keeps them.
   - Registry validation, `git fetch upstream`, and the start point in `accepted_sync.json`.
   - **Overwrite warning**: lists upstream files with local changes which are neither registered nor
     skipped, each with its last local commit. It never stops the chain. Before the pull, register
     them or let them be overwritten.
3. **Factual diff** (`prep_analyzer.py`): writes `prep_report.md` and `prep_manifest.json`.
   - If `prep_manifest.json.discuss_paths` is non-empty, STOP before `execute_sync.py`. Stage 2 resolves
     them (see § Pull).
   - If `prep_manifest.json.blocker_paths` is non-empty, STOP before `execute_sync.py`. Deletion
     blockers may be acknowledged in `<thread_dir>/run_acknowledged_blockers.txt` (one path per line;
     `#` comments allowed); this never enables the fast path. Collision blockers need registry
     changes.
   - These lists do not block the pull, but Stage 2 must classify them:
     - `needs_classification_paths`: upstream additions, mirrored verbatim. Register one only if it
       needs a local divergence.
     - `unregistered_local_paths`: local files with no upstream counterpart; register them.
     - `upstream_deleted_orphans`: keep as a registered divergence, or delete to match upstream.
4. **Triage**: the fast path applies when nothing localized is touched (`docs/` paths go to the
   translation queue and do not count). Then skip Stages 2–3: prepare the Pre-pull commit (thread
   files), follow `sync_status.py --section pull`, prepare the Sync commit, and go to Stage 4. The verdict
   is advisory.

### Stage 2: Analysis
**Goal**: Decide how each upstream change enters the fork, get approval, then pull.
**Runs**: the orchestrator, with one `sync-pro` per area.

1. **Analyse.** Dispatch areas (mode: analyse), at most 2 at the same time. Every changed path gets one class: port /
   mirror / preserve / discuss / inspired / skip / docs. The analysis must also cover:
   - The actual upstream diff of every path mapped to a shadow or `inspired_by_upstream` copy. Use
     `mapped_actions[].local_target_path` when present, `local_path` otherwise. `"target_exists": false`
     means that the derived file does not exist: the shadow is renamed (`_ru`/`_sbs` suffix) or there is none.
     Check which.
   - `git diff --name-status <from>..<to> -- tests/`, and local `tests/` that import upstream symbols
     changed in range. Record upstream-test watch items in the source file's registry `watch_for`
     (`tests/` is skip_sync and cannot hold registry entries).
   - For framework major-version migrations, an AST scan of the framework's calls in local files,
     with doubtful APIs probed via `uv run --no-project --with <pkg>==<ver> python <script>`.
2. **Decide.** Most decisions are simple; settle those yourself and discuss only the complicated ones.
   Read `kamma/upstream_sync/decision_history.md` first; do not ask again what it settles.
   - **Decide yourself** when the registry rule, a past ruling or upstream makes the answer
     clear, including for `discuss: true` items. Record it as `DECIDED` in `dynamic_plan.md`, with a
     one-line reason.
   - **Discuss first** (⛔ USER GATE), with a recommendation, when there is real doubt: reasonable
     options with different results, conflicting local and upstream behaviour, a local feature or data
     that would be lost, or a large migration. Record the outcome as `RESOLVED`.

   Never hide doubt behind `DECIDED`. Batch independent questions; take dependent ones in order. If
   nothing needs discussion, continue. The user never has to edit a file.
3. **Plan.** Resume each `sync-pro` with its decisions (mode: plan). Write `dynamic_plan.md` as a
   short index: decisions, area order, the agent for each area plan, registry changes needed before
   the pull, and items for the user to check in Stage 4.
4. **Approve** (⛔ USER GATE). Summarise the plan for approval: `RESOLVED` decisions, every
   `DECIDED` item in one line each so the user can object, intended behaviour of difficult edits,
   risks, and deliberate skips. The user sees exact code in the diff later.
5. **Pull**, once the plan is approved: follow § Pull below.

#### Pull

1. Apply the pre-pull registry changes. If they affect the manifest, rerun
   `uv run python3 kamma/upstream_sync/scripts/prep_analyzer.py <thread_dir>` (not `stage1.py`, which
   fetches). If `to_upstream_sha` changed, analyse the extra commits before continuing.
2. In `prep_manifest.json`, set `discuss_paths` to `[]` once the user has approved the plan. A prep rerun
   fills it again, so do this last. Acknowledge deletion blockers in `run_acknowledged_blockers.txt`
   and drop lines that no longer apply; a stale line fails verification.
3. Put run-specific exclusions in `<thread_dir>/run_exclusions.txt` if needed.
4. Check with `uv run python3 kamma/upstream_sync/scripts/execute_sync.py <thread_dir> --dry-run`.
5. Update `handoff.md`, then prepare the Pre-pull commit (⛔ USER GATE). Change no file between that
   commit and the pull, or the clean-tree check fails.
6. `uv run python3 kamma/upstream_sync/scripts/execute_sync.py <thread_dir>`
   - It pulls the analysed `to_upstream_sha`, even if upstream has moved; newer commits wait for the
     next sync. It stops if that SHA has left upstream history.
   - It removes files upstream deleted, except protected paths and submodules (see the
     `propagate_upstream_deletions` docstring).
   - `execute_sync.py <thread_dir>` leaves changes unstaged by default. Do not use `--stage`, because it runs `git add .`.

#### Area plan contents

Each item in `area_plans/<area>.md` is a `[ ]` checkbox assigned to one agent:
- **`sync-fast` (literal):** exact path, exact anchor, exact code to insert, replace or delete, and a
  verify command. It must be executable with no judgment and no other files.
- **`sync-pro` (difficult):** exact paths, the upstream change to mirror, the intended behaviour, the
  local changes to keep, and a verify command. Do not write out the code.

Every item also needs:
- **Structural refactor check.** Say whether the upstream diff restructures the file (type hints,
  `os` → `pathlib`, `print()` → `pr.*`, dead code removal, signatures). If yes, every registered
  shadow and `inspired_by_upstream` copy gets those changes too, not only the feature. If no, write
  "none found".
- **Union-type propagation.** When an upstream type or union changes (`TypeAlias`, `Literal`,
  `TypedDict`), update ALL sibling localized classes (`_ru`, `_sbs`, `_dps`, `_ta`).

"Figure out X" or "check Z" means the item is incomplete.

#### Merge scope vs. verbatim pull

**The registry is the sole source of truth for what gets merged.** The decision is
binary, per path:

1. **Registered as a maintained local special** — appears in `registry.json` under
   `modified_upstream_files`, `unique_paths`, `inspired_by_upstream`, `russian_copies`,
   `sbs_copies`, `dps_copies`, or `tamil_copies`.
   → **3-way merge.** Layer local changes on top of upstream; preserve local content.

2. **Not registered** — everything else.
   → **Pull and overwrite verbatim.** Zero permitted local divergence. No divergence
   analysis. No discuss item. If the checkout would clobber a local edit, that edit was
   never sanctioned; discard it.

There is no third "found a local edit, so preserve it" category. A genuine local edit
in an unregistered file means one of two things:
- it should be a registered special → register it (this is the ONLY correct use of the
  local-commit sweep), or
- it should not exist → overwrite it (if still valid, PR it upstream, don't keep a
  local delta).

**The local-commit sweep's only purpose is detecting missing registrations, never
preserving unregistered edits.** Output should be phrased as "these unregistered files
have local edits — register them or let them be overwritten," not "preserve these."

**Area-specific policies:**
- **`docs/` is upstream-only, mirrored exactly.** Never register local files under
  `docs/`. The only maintained docs surface is `docs_rus/` (a direct translation of
  `docs/` with the few documented no-translate exceptions). Local files that have crept
  into `docs/` are removed to match upstream unless something local references them.
- **RU surfaces link RU docs.** When porting upstream docs links
  (`https://digitalpalidictionary.github.io/<page>/`) into RU shadows (webapp
  `ru_templates/`, GoldenDict `ru_components/`, kindle RU, etc.), rewrite them to
  `https://devamitta.github.io/dpd.rus/<page>/`. If `docs_rus/<page>.md` does not exist
  yet, confirm the page is in `docs_translation_queue.md` and note the dependency in
  `handoff.md`.
- **`audio/` is always synced with upstream.** No local audio scripts are maintained;
  upstream-deleted audio files are deleted locally to match.
- **`scripts/*` folders are plain upstream sync targets.** Local-only READMEs or helper
  files added into upstream script dirs are removed, not registered, unless they are a
  deliberate registered `unique_paths` fork feature.
- **`AGENTS.md` merge is scope-filtered.** Only merge upstream rule additions that
  govern files/areas we actually maintain (registered specials) or our own sync
  process. Do not adopt upstream-only workflow rules for work we do not perform —
  scope-filter upstream `AGENTS.md` rule additions against the fork mission in
  `kamma/project.md`.

**Stage 2 guardrail:** Before flagging any path as discuss/preserve, assert it is
present in the registry; if not, classify as verbatim-pull or as a registration
candidate — never open a discuss item for an unregistered path.

**Shadow category rule**: one local shadow path may appear in exactly one registry category. `dps_copies` is the single category for mixed/shared fork shadows, including files that combine Russian, SBS, Tamil, or general DPS behavior. Do not duplicate a DPS shadow into `russian_copies`, `sbs_copies`, or `tamil_copies`.

### Stage 3: Execution & Verification
**Goal**: Apply the approved plan on top of the pull and prove it works.
**Runs**: `sync-pro` and `sync-fast`, one at a time, in `dynamic_plan.md` order.

1. **Execute** each area plan following the **Iron Rule**. After each dispatch check the item marks
   and `git diff --stat`. If `sync-fast` stops on a missing anchor or an uncovered failure, send it to
   that area's `sync-pro`. If a decision must change,
   or a new complicated question appears, stop and ask the user first.
2. **Verify** (orchestrator):
   - `uv run pytest tests/test_shadow_parity.py tests/test_shadow_cleanup.py tests/test_namespace_isolation.py tests/test_template_syntax.py -v`
   - `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`
   - `uv run python tests/smoke_test_sync.py`: mini DB, all exporters, webapp and GUI. Run it again
     if cleanup removes anything.
   - `uv run python3 kamma/upstream_sync/scripts/check_submodule_pins.py <thread_dir>`: every pinned
     submodule commit exists on GitHub, and no upstream or `.gitmodules` path lacks a pointer. It
     needs network and only reports. If a pin is missing, stop and ask the user which commit to use; do not copy
     upstream's pin without checking that it exists too.
   - **Who starts a changed script?** For every script that this sync changed and that is started on its own
     (`main.py`, exporters, build steps), run
     `git grep -n -F '<script>' -- .github/workflows scripts/bash scripts/cl_dps scripts/server_dpdict`.
     If the script lost local content (Russian, SBS, Tamil), every workflow of ours that needs it must start
     our shadow instead. (The sync of 2025-12-17 took it out of `exporter/goldendict/main.py`; "DPD + RUS" was
     released without Russian for a year.)
   - The checks in § Stage 3 gotchas.
3. **Clean up:**
   - `uv run python3 tests/test_shadow_cleanup.py --folder <folder>` lists orphans; ask the user
     before using `--apply`.
   - **Template audit:** in `ru_components/templates/`, `sbs_templates/` and `ru_templates/`, use `rg`
     to find `.jinja`/`.html` files no code references. If upstream has no equivalent, delete it
     with `git rm`. If it does, check that inline rendering replaced it before deleting. Record findings
     in `handoff.md` first. `exporter/webapp/sbs_templates/` holds only the templates that differ:
     SBS pages take every other file from `exporter/webapp/templates/`, so a file absent there is not
     an orphan. A new upstream template reaches SBS pages by itself, but its globals and route context
     must be in `exporter/webapp/main_ru.py`: without them the SBS page shows an empty value, or raises
     on `x.y` or `| tojson` of a missing value.
     `tests/test_sbs_webapp_templates.py` fails when an SBS file equals upstream's: delete it.
   - Update `registry.json` to the new state.
4. **Prepare the Sync commit** (⛔ USER GATE). The user reviews `git diff`. First check
   `git status --short` for files that are not from this sync, then stage the sync's files by name;
   never `git add .` or `git add -A`, because other sessions share the tree. Exclude `resources/`
   submodule pointers unless the user asks. As a last check, take out any moved pointer staged by
   mistake (added and removed submodules stay staged):

   ```
   git diff --cached --raw --diff-filter=M | awk '$1==":160000"{print $NF}' | xargs -r git restore --staged --
   ```

   It also takes out a new pin the user approved, so stage that one after this command. Then run
   `check_submodule_pins.py <thread_dir>` again: it reads the index, so only now does it see exactly
   the pins that will be committed.

   Give the user the Stage 4 test checklist, write the handoff, and end the Main session.

### Stage 4: Verification & After-sync
**Goal**: Human verification, then close the sync record.
**Runs**: the orchestrator; difficult fixes may go to a `sync-pro`.

1. **Shadow no-ops.** Once the Sync commit exists, run
   `uv run python3 tests/check_shadow_modifications.py`. For each deliberate skip in the plan, add a
   ledger entry with that commit's full SHA and the plan's reason. Fix anything else it reports.
2. **Manual verification** (⛔ USER GATE). Say exactly what to run and check: build via
   `dpd-makedict` or `scripts/cl_dps/dpd-build-db`, spot-check RU and SBS output in GoldenDict and the
   webapp, plus the plan's watch items and the open checks in `next_sync.md`. Fix what the user reports, in this session. Only **"all is
   good, proceed"** releases the gate; until then, no retrospective and no finalize.
3. **Retrospective.** Copy `kamma/upstream_sync/templates/retrospective.md` to
   `<thread_dir>/retrospective.md` and sort every friction note into:
   - **landed**: fixed in code this sync.
   - **promote**: apply the rule or code change now, or record it in `archive_improvements.md` AND
     create a follow-up thread in `kamma/drafts/`, named under "Open after finalize". An item that only
     waits for the next sync goes into `kamma/upstream_sync/next_sync.md` instead, and nowhere else.
   - **drop**: a one-off, with the reason.
   Add recurring decisions and the user's objections to `decision_history.md`, and fill in the
   "Sync figures" table. Once 5 archived retrospectives have that table, suggest the improvement
   review described in `next_sync.md`, "Decide at the five-sync review", to the user; do not start it unasked.
   Delete each finished item from `next_sync.md` and write its result in the retrospective. Leave the
   unfinished ones, and add new checks there. A check that is possible only after the push (releases, server
   update) stays in the file: tell the user what to run, and the session that sees the result deletes the item.
4. **Finalize.** If accepted, run `uv run python3 kamma/upstream_sync/scripts/finalize_accepted_sync.py <thread_dir>`.
   It refuses to run without `retrospective.md`.
5. **Archive** the thread with `git mv <thread_dir> kamma/archive/`, then prepare the Close commit
   (⛔ USER GATE). `kamma/archive/` is gitignored, so a plain move would drop the thread from git; add
   files not tracked yet with `git add -f <file>`.

---

## Docs Translation Track (async)

**Goal**: Track `docs/` changes that need Russian translation without blocking the code sync. This
track carries no stage numbers — it runs in its own session(s), independent of any sync thread.

During Stage 1 prep, `prep_analyzer.py` appends any changed `docs/` paths in the sync range to
`kamma/upstream_sync/docs_translation_queue.md` (one unchecked item per path; a path already queued
unchecked is not duplicated, but a path whose only queue entry was checked off is re-added). The
code sync commit does **not** block on translation — the queue is drained in a separate session.

See the queue file for pending items: `kamma/upstream_sync/docs_translation_queue.md`.

**Original goal (still applies when draining the queue):** Ensure `docs_rus/` is a complete, up-to-date Russian translation of `docs/`.

`docs/` is upstream-owned and accepted verbatim during sync. `docs_rus/` is the maintained Russian translation — every file in `docs/` must have a counterpart in `docs_rus/` (except `docs_rus/dpd_rus.md`, `docs_rus/contributing/rus_collaboration.md`, and `docs_rus/technical/dpd_headwords_table_ru.md` which are local-only). Never add local content to `docs/`.

**No-translate files (HTML redirect pattern):** Some `docs/` files do not need Russian translation (e.g. `changelog.md` — mostly Pāḷi data and GitHub issue numbers). For these, the canonical approach is an HTML meta-redirect file: `docs_rus/file.md` redirects to an external URL. This satisfies the parity check (file exists) and MkDocs correctly handles it during build. Add such files to `NO_TRANSLATE` in `check_docs_parity.py` to skip staleness checks.

**Threadless runs:** `check_docs_parity.py` accepts an optional `thread_dir` argument. Run it with no
`thread_dir` for a normal Docs Track session: it derives the range from `accepted_sync.json`'s last
accepted SHA through `HEAD` instead of a manifest range, and skips writing `docs_parity_report.md`
(report output is thread-scoped and optional). Pass a `thread_dir` only when the session needs a
written report for handoff.

**One session, on ADVANCED:**
1. **Check.** Run `uv run python3 kamma/upstream_sync/scripts/check_docs_parity.py <thread_dir>`. The
   sync thread may already be archived; use its archive path. It reports the manifest's exact
   `from_upstream_sha -> to_upstream_sha` range and writes `docs_parity_report.md`.
2. **Plan.** For each queued path choose: full translation, targeted update, or no-translate redirect.
   Write `docs_translation_plan.md` in the working folder with:
   - **Terminology glossary**: EN → RU pairs taken from 3–5 existing `docs_rus/` files (headword,
     inflection template, root family, deconstructor, lookup, etc.).
   - **Translation rules**: keep Pāḷi terms, product names, image paths, code blocks, URLs and HTML
     anchor IDs unchanged; translate headings and alt text.
   - **Per-file tasks**: source path, target path, and "full translation", or the exact diff and
     "update only changed sections".
3. ⛔ USER GATE: present `docs_translation_plan.md` for approval.
4. **Translate.** Dispatch `sync-fast` with the plan: missing files first, then stale ones, then
   `mkdocs_ru.yaml` nav for new files. It sends unclear terminology back to you.
5. **Verify.** Read a sample of the translations against their sources, run
   `uv run python3 kamma/upstream_sync/scripts/check_docs_parity.py <thread_dir> --strict`, and check
   off the finished queue items. `STALE` only means the English page changed in range, so the command
   exits 1 even after an update: pass means nothing is `MISSING` or `UNEXPECTED`, and every `STALE`
   file was updated per the plan.
   Also run `uv run pytest tests/test_dps_docs_parity.py -v`, because `check_docs_parity.py` sees only
   `.md` pages. Once it passes, add it to `.github/workflows/fork_checks.yml`.
6. Prepare the Docs commit (⛔ USER GATE).

---

## Stage 3 gotchas

Recurring pitfalls captured from past sync runs. Check these before declaring a shadow clean.

- **SBS files may need an explicit `from tools.utils import …` (F-2).** When upstream adds a
  utility import, the SBS shadow does not inherit it automatically. If upstream adds
  `from tools.utils import some_helper`, also add `from tools.utils import some_helper` to the
  SBS shadow manually — do not assume it comes for free via the restore.

- **Use `\bopen\(` or `[^.]open\(` when grepping for bare `open()` (F-3).** A plain `grep open`
  also matches `pathlib.Path.open(`, `re.compile("open")`, and method names like `is_open`.
  Use `rg '\bopen\('` or `rg '[^.]open\('` to find only unqualified `open()` calls that may need
  to be ported to `Path.open()` or `pathlib.Path.open`.

- **Dropping an upstream import requires a parity whitelist addition (F-5).** If the shadow
  intentionally omits an import that upstream retains (e.g., a deprecated helper that the
  shadow replaces with its own logic), add a `WHITELIST` entry to
  `tests/test_shadow_parity.py` for that import, or the parity test will fail on every future
  sync. Run `uv run pytest tests/test_whitelist_liveness.py` afterward to confirm the entry is
  in the correct FQ form.

- **A sync can merge `.gitmodules` but drop the submodule pointer (archive §30);
  `check_submodule_pins.py` (§ Stage 3 step 2) reports it.** Fix a missing one with
  `git update-index --add --cacheinfo 160000,<sha>,<path>` and commit the pointer alone.

- **`unique_paths` only blocks deletion (December 2026).** The pull still overwrites such a file if
  upstream has the same path. To keep local content, list the file in `modified_upstream_files` or
  `no_sync_files`.

- **The smoke test rewrites tracked files (December 2026).** After it, run `git status` and restore
  `exporter/kindle/ru_components/epub/OEBPS/` and `shared_data/changed_templates` if only the test
  changed them.

- **Count files for the commit title after staging (December 2026).** Use
  `git diff --cached --name-only`; `git status --short` shows a new folder as one entry.

---

## Registry Categories

| Category | Description |
|---|---|
| `modified_upstream_files` | Upstream files where this fork diverges. Requires manual porting of new features. |
| `russian_copies` | Shadow files mirroring upstream with Russian additions. Strict parity enforced. |
| `sbs_copies` | Shadow files mirroring upstream with SBS additions. Strict parity enforced. |
| `dps_copies` | Shadow files mirroring upstream with shared DPS fork additions. Strict parity enforced. `dps_copies` is the single category for mixed/shared fork shadows and for local upstream shadows that are not cleanly Russian-only, SBS-only, or Tamil-only. |
| `tamil_copies` | Shadow files mirroring upstream with Tamil additions. Strict parity enforced. Primary shadow: `db/tpd/tpd_to_lookup.py` → `db/epd/epd_to_lookup.py`. |
| `inspired_by_upstream` | Local files derived from upstream but structurally diverged. No strict parity; backport useful improvements only. |
| `unique_paths` | Fork-only cleanup inventory, not sync targets. |
| `no_sync_files` | Infrastructure files that must never be overwritten. |
| `skip_sync_patterns` | Upstream-owned or irrelevant paths excluded from Stage 1 analysis only. They are still synced unless also listed in `no_sync_files`. |

---

## Sync Scope

This fork supports **four locales**: Russian (`_ru`), SBS (`_sbs`), DPS (`_dps`), and Tamil (`_ta`).
**ALL four locales are always in scope.** "Pre-existing" namespace isolation failures, ruff errors,
or test failures in ANY locale are NOT acceptable and MUST be fixed, not deferred.

- Shadow copy failures (ruff errors, unused imports, dead code) in `*_ru.py`, `*_sbs.py`, `*_dps.py`
  files are in scope regardless of when they were introduced.
- Tamil symbols (`_ta`, `ta_`, etc.) in `_dps` files are valid and the test enforces them — fix
  violations, never whitelist them.

---

## Symbol Naming Policy

Enforced via `tests/test_namespace_isolation.py`:

1. **Tier 1 — Identical to Upstream**: No locale marker. Keep upstream name exactly.
2. **Tier 2 — Modified from Upstream**: Locale suffix only (`_ru`, `_sbs`, `_dps`, or `_ta`). Never use both a prefix and a suffix.
3. **Tier 3 — New (no upstream counterpart)**: Use descriptive name + locale suffix.
4. **HTML IDs**: Always prefix with locale (`ru_`, `sbs_`, `dps_`, `ta_`).
5. **Intrinsic semantic markers** (e.g., `RpdData`, `TpdData`): allowed without added suffix — listed
   in `EXCEPTIONS` in `test_namespace_isolation.py`. Do not add to exceptions without clear justification.

**DPS files (`*_dps.py`)** may contain Tamil-specific symbols with `_ta` marker — the test accepts
`_dps`, `_ru`, `_sbs`, and `_ta` as valid markers for these files.

**Locale flags** (in `config.ini [dictionary]`): `show_ru_data`, `show_sbs_data`, `show_ta_data` — each threads through the same call chain via `main_sbs.py`.

---

## Discussion Flag Protocol

If a file has `discuss: true` in `registry.json`:
1. **STOP**. Do not modify it before the plan is approved.
2. Read the upstream diff and the `discuss_reason`, then handle it by § Stage 2 step 2: discuss it if
   there is real doubt, otherwise list it as `DECIDED` for the plan approval.
3. ⛔ USER GATE: the plan approval is the explicit approval for these files.

---

## Sync State Artifacts

- `accepted_sync.json`: durable record of the last accepted upstream SHA, date, and ref.
- `prep_manifest.json`: Stage 1 machine-readable snapshot of the analysed upstream range.
- `dynamic_plan.md`: Stage 2 index of decisions, order and agent assignments.
- `findings/<area>.md`, `area_plans/<area>.md`: per-area analysis and executable plans.
- `execute_sync_done.json`: written by `execute_sync.py` once the pull completes.
- `reviewed_shadow_noops.json`: durable ledger of reviewed upstream shadow changes that needed no
  local edit. Entries are exact to the Sync commit and changed path set, so future upstream changes to
  the same source still get flagged.
