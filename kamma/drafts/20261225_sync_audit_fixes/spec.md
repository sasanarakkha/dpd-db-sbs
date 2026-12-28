# Spec: Upstream sync, small fixes from the December audit

- **Status:** draft, not approved. Nothing below is implemented.
- **Origin:** audit of `/update-upstream` on 2026-12-25, after the first real sync with the sync-pro flow.
- **Issue:** https://github.com/sasanarakkha/dpd-db-sbs/issues/51
- **Plan:** `plan.md` in this folder.
- **To start:** move this folder to `kamma/threads/` after approval.

## Verdict of the audit

The workflow is good. Do not redesign it. Make the five small fixes below, then leave the process alone
until the review planned after five syncs (`archive_improvements.md` §31).

What already works:
- November took 10 sessions and 11 commits. December took 5 commits including docs, for 150 upstream
  commits. Stages 1–3 fit in one session. The exact number of closing sessions was not recorded.
- Apart from docs, which have their own queue, every December shadow file left unedited is mentioned in
  the thread's `findings/`. The audit checked that a mention exists, not the quality of each reason.
- On 2026-12-25: 252 sync tooling tests passed, the registry was valid, the shadow check was clean.

## The five fixes

### 1. Check that submodule commits exist on GitHub
- **Problem:** the pinned `resources/other-dictionaries` commit `0af3762a` was gone from GitHub. The Russian
  release failed on 2026-12-23 and 2026-12-24 with `not our ref 0af3762a…`. Commit `02c8254c4` fixed the pin.
- **Missed warning:** `findings/infra.md` line 176 of the December thread names this submodule and says
  "Whether the remotes hold them was not checked."
- **Related gap:** the guide says to exclude submodule pointers from the Sync commit, but gives no command to
  check it. Since 2026-12-28 it says to stage files by name instead of `git add .`, which did stage a moved
  pointer; one named by mistake would still get in.
- **Fix:** a small script run in Stage 3, and an exact staging command. The script also replaces the manual
  `git ls-tree` comparison in § Stage 3 gotchas (archive §30).
- **Evidence it works:** GitHub answers 422 for the dead commit and 200 for the current one. On 2026-12-25
  all 11 current pins existed.
- **Limit:** upstream's own pins for this submodule (`0053679a4`, `52a178f81`) are also missing on GitHub, so
  copying upstream's pin is not a remedy.

### 2. Use the same fetch in both scripts
- **Problem:** `stage1.py` got `--no-recurse-submodules` in December, but `execute_sync.py` still runs plain
  `git fetch upstream`. If upstream moves between prep and pull, a dead submodule remote stops the pull.
- **Evidence:** reproduced in a throwaway repo: plain fetch exits 1, the other exits 0.
- **Effect today:** it stops before any file changes, so nothing is damaged.

### 3. Remove a check that cannot fail
- **Problem:** `run_sync_assertions()` lists new templates with `git diff --diff-filter=A <sha>`. The pull leaves
  new files untracked, and `git diff` does not show untracked files, so it always prints "no new templates".
- **Evidence:** reproduced in a throwaway repo. The December pull added `exporter/webapp/templates/welcome.html`.
  The existing test hides the fault, because its mock returns a result real git would not give.
- **Fix:** delete the check. Stage 1 already lists new files in `needs_classification_paths`.

### 4. Block database writes by analysis agents
- **Problem:** in December an analysis agent changed 739 rows of the live `dpd.db`. The only protection now is a
  sentence in `sync-pro.md` asking for a copy. Most project code opens the live path by itself.
- **Fix:** run probes with `DPD_GUI2_ROLE=contributor-server`. `db/db_helpers.py` then sets
  `PRAGMA query_only = ON`.
- **Evidence:** on a clone of `dpd.db`, an `UPDATE` was refused with the variable and went through without it.
- **Limit:** it covers code that uses `get_db_session`. Code with its own `sqlite3.connect` or `create_engine`
  still needs a copy.

### 5. Make the "Sync figures" table usable
- **Problem:** several December rows say "not recorded", so the five-sync review would have little to compare.
  The release failures appear nowhere, because they came after closing.
- **Fix:** keep only figures that can be counted, and add one row for problems found after the previous sync
  closed, filled from `git log` and the release runs.

## Can wait

Small and harmless. Not part of the plan's main phases; the plan has short recipes for them.

6. `~/.claude/commands/update-upstream.md` is the only sync file not in git.
7. The thread `plan.md` checklist is hardly used: 0 of 24 items ticked in December, 2 of 41 in November.
   `handoff.md` and `sync_status.py` carry the real status.
8. `sync_status.py` ends Stage 3 on "All items in dynamic_plan.md marked [x]", but the items now live in
   `area_plans/`.
9. `prep_analyzer.py` gives a `local_target_path` that does not exist when the shadow file has another name,
   e.g. `ru_templates/epd_summary.html` (the real file is `rpd_summary.html`). Agents noticed it both times.

Items 8 and 9 were found in the audit but left out of the chat summary.

## Needs the owner's decision: `resources/other-dictionaries`

Outside this work. Nothing here may touch it without an explicit yes.

- The local checkout is still on the missing commit `0af3762a`. `git add .` would bring back the broken
  pin, and `execute_sync.py` refuses to pull while the pointer differs.
- **Correction to the chat summary**, which said at least 5 commits are not in the new pin. The submodule's
  history was rewritten, so the two have no common ancestor. The old side has 16 commits: 12 exist in the
  new history with the same change; the other 4 are early setup commits (`fe03e89`, `ec74555`, `7a7b805`,
  `14bb9de`). Whether their content is fully in the new history was not checked.
- 10 files have uncommitted edits (23 lines added, 23 removed). These exist only on this computer.

## Not included
- Changes to stages, sessions, gates, agents' roles, the Iron Rule or registry categories.
- Updating any submodule pointer.
- Loosening the clean-tree check before the pull.

## How we'll know it's done
- Every `→ verify` line in `plan.md` passes.
- The new checker reports the known dead commit as missing, and passes on the current pins.

## Confidence
8/10. Only one real sync has used the new flow, and its cost was not recorded.
