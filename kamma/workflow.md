# Project Workflow

## Guiding Principles

1. **The Plan is the Source of Truth:** All work must be tracked in `plan.md`
2. **Keep the Project Tech Notes Up to Date:** Changes to tools, constraints, resources, or working assumptions must be documented in `tech.md` *before* implementation
3. **Write Tests:** Write tests for new functionality where appropriate
4. **Non-Interactive & CI-Aware:** Prefer non-interactive commands
5. **Review the Work Before Calling It Done:** Implementation is not complete until it has been reviewed

## GitHub Issue Continuity

If a thread is tied to a GitHub issue, preserve that issue number prominently from start to finish.

1. Include the issue number in the thread title or description.
2. Include a dedicated issue reference near the top of the thread `spec.md`.
3. Include the same issue reference near the top of the thread `plan.md`.
4. Do not drop or rewrite the issue reference during implementation, review, or finalize.

## Task Workflow

Work through tasks in this order:

### Standard Flow (Finite Threads)

1. **Select Task:** Choose the next available task from `plan.md` in sequential order

2. **Mark In Progress:** Edit `plan.md` and change the task from `[ ]` to `[~]`

3. **Implement:** Write the code to complete the task. Follow the project's coding standards and conventions.

4. **Test:** Run relevant tests to verify the implementation works correctly. If a check fails, try to fix the code up to 2 times, and never weaken the check. Continue only if the failure existed before this thread and is recorded as pre-existing. A failure this thread caused must be fixed before the task is ticked.

5. **Update Plan:**
   - Update `plan.md`: change the task from `[~]` to `[x]`.

**Document Deviations:** If implementation differs from the notes in `tech.md`, update `tech.md` inline with a dated note explaining the change — then continue without stopping.

### Loop Flow (Standing Threads)

1. **Select Thread:** Choose the active loop thread.

2. **Run Cycle (`2-do`):**
   - Read stable `spec.md`, `plan.md`, `learnings.md`, and current `handoff.md`. Read past cycle records only when one is needed.
   - **Report:** Identify the next issue or task.
   - **Analyze:** Propose a fix and validation.
   - **Hard Stop:** Present the analysis and wait for explicit user approval before any source or test edits.
   - Implement only the approved scope.
   - Run the defined validation.
   - Record the cycle in `cycles/NNNN_slug.md`.
   - Update `handoff.md` and curate `learnings.md`.
   - The loop stays open.

3. **Review Cycle (`3-review`):**
   - Review only the latest cycle: its diff and validation evidence.
   - Record the verdict in the cycle file. Do not write a whole-thread `review.md`.
   - The loop stays open for the next cycle.

4. **Finalize Loop (`4-finalize`):**
   - Only run when the user declares the loop complete according to its `spec.md`. Do not archive per cycle.
   - Archive the thread.
   - Promote only workflow-general or repo-general lessons from `learnings.md` to `kamma/lessons.md`.

### Thread Checklist

For finite threads. Use it after all tasks are ticked.

1. **Fix Review Findings:**
   - Apply valid findings from `/kamma:3-review`.
   - Re-run relevant tests and verification.
   - Repeat review if needed until blocking issues are resolved.

2. **Finish the Thread:**
   - After review is clear, run `/kamma:4-finalize`.
   - Mark the thread complete, sync project docs, and archive the completed thread there.
   - If the thread references a GitHub issue, use the preserved issue number to post a summary comment and close the issue during finalize.

### When a Phase Ends

**Trigger:** Executed when a task completes a phase in `plan.md`.

1.  **Announce:** Inform the user that the phase is complete.

2.  **Run Tests:** Execute the most relevant local verification for the affected area.
    -   If verification fails, try to fix the code up to 2 times, and never weaken the check. Continue only if the failure existed before this thread and is recorded as pre-existing in `plan.md`. A failure this thread caused must be fixed before the task is ticked.

3.  **Record Remaining Gaps:** If the phase cannot be fully validated yet because the broader feature is still incomplete, note what was checked and what must wait until end-to-end verification.

4.  **Update Plan:** Record the phase completion in `plan.md`.

### Before You Mark It Done

Before marking any task complete, verify:

- [ ] Implementation works correctly
- [ ] Relevant tests pass, or a failure is recorded as pre-existing
- [ ] Code follows project's style guidelines
- [ ] No linting errors, or a failure is recorded as pre-existing
- [ ] Documentation updated if needed

## Commit Guidelines

Follow the project's commit conventions. If none defined, use:

```
<type>(<scope>): <description>
```

If the thread references a GitHub issue, the suggested commit message must also reference that issue number, for example `fix(parser): handle empty input (closes #123)`.

### Types
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation only
- `refactor`: Code change that neither fixes a bug nor adds a feature
- `test`: Adding missing tests
- `chore`: Maintenance tasks

## A Task Is Done When

1. All code implemented to specification
2. Relevant tests passing, or a failure recorded as pre-existing
3. Code passes linting, or a failure recorded as pre-existing
4. `plan.md` updated

## Project Rules

These rules and the Kamma section of the global `AGENTS.md` win over the text above.

- **Upstream syncs** follow `kamma/upstream_sync/guide.md`. Where it differs from this file, the guide wins.
- **Registry step in every plan:** when a plan changes files that have a description in `kamma/upstream_sync/registry.json`, `/kamma:1-plan` adds a step for it to `plan.md`. The step names these files and says: compare `local_changes` and `watch_for` of each one with the new code, correct them, then run `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`. The validator does not notice an outdated description, so a pass is not enough. Repeat the step after every later change to these files, also one the owner asks for while testing.
- **Waiting threads:** when the owner asks what is next, and at the end of every `/kamma:4-finalize`, read the table "Waiting for something outside" in `kamma/roadmap.md`. Check each GitHub link in it with `gh` for a new reply or a changed state, write the date in "Last checked", and tell the owner what has changed. Do not start a waiting thread without the owner's approval.
- **Checks after big changes wait for the next upstream sync** (owner, 2027-01-01): the releases, the database rebuild and the server update run as the routine after each sync, so what a large change still needs checked there is checked then. List it only in `kamma/upstream_sync/next_sync.md`, never in the roadmap, a draft or a thread kept open for it, and do not offer it as work to do now.
- **Audit of our own scripts:** when the owner asks what is next, and at the end of every `/kamma:4-finalize`, run `uv run python3 kamma/improve/scripts/audit_status.py` and tell the owner the result in one line. It counts the scripts that the audit has not seen in their present version: new ones, and every change since, usually made with a weaker model. Suggestions wait: `/pipeline-improvement`, on Sonnet (effort medium). Ten or more scripts wait, or some are "not tested yet": recommend `/pipeline-improvement audit 10` on Opus (effort max), for a time when allowance is left over, with a new session for each ten. If its line "Lessons about this skill" recommends `/pipeline-improvement improve`, pass that on, too. It is only a hint and blocks nothing.
- **Threads that change the content of the database** (headwords, the Russian or the SBS table) follow the rules and decisions of the skill `/edit-db`:
  - **Plan:** read `kamma/edits/guide.md` and the matching sections of `kamma/audit/decisions.md` (`## Many entries` always). If the spec goes against a rule or a decision, ask the owner.
  - **Do:** read both again before the first change. A decisions file inside the thread is only a worksheet.
  - **Review:** check the changes against these rules and decisions.
  - **Finalize, before archiving:** move new general rules to `guide.md`, and the owner's decisions to `kamma/audit/decisions.md` (what counts: `guide.md` → Record of decisions). `uv run python kamma/edits/scripts/decisions.py check` must exit 0.
