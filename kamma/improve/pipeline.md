# Pipeline Improvement Skill

## Purpose

Slowly and continuously improve our own scripts — one honest change at a time.
Review everything; change only what genuinely needs it. Coverage over churn.

**Scope**: all Python and shell scripts of this fork, wherever they lie. `audit_status.py` finds them.
Not ours, and so left out: every file that upstream has (in the commit that
`kamma/upstream_sync/accepted_sync.json` names, or in its last fetched state), even with lines of our
own in it, and the copies of upstream scripts (the `*_copies` in `kamma/upstream_sync/registry.json`),
because they have to stay like their model. Tests are reviewed together with their script. Archives
and the drafts of threads are left out.

**Never finished, nothing to reset**: there is no queue to keep. The lines in
`kamma/improve/log.md` end with a version of the script. A script waits for a review as long as its
present version stands in none of its lines. So new scripts and later changes come up by themselves.

## Overview for the owner

The owner does not have to remember the options. Begin every run of `/pipeline-improvement` without an
argument with this table, as it stands here:

| You type | What happens | Model tier (suggested effort) |
| --- | --- | --- |
| `/pipeline-improvement` | shows the saved suggestions and applies the ones you approve | Fast: Sonnet (medium) |
| `/pipeline-improvement`, nothing saved | reviews the next script together with you | Pro: Opus (max) |
| `/pipeline-improvement audit 5` | reviews five scripts alone, without questions, and saves suggestions; without a number, all that wait | Pro: Opus (max) |
| `/pipeline-improvement project` | checks how our scripts work together: asks which chain of work (release, decks, database, gui, web, translation, sync) or the whole project, and gives you a short list; changes nothing | Pro: Opus (max) |
| `/pipeline-improvement improve` | improves this skill from its collected lessons, with your approval | Pro: Opus (medium) |

The rule is the tier: if a part needs Pro and you are a weaker model, say so and stop. The effort is
only a suggestion: go on with the one that is set. Effort max is only for the heavy part: the report of `audit` and `project` ends with the advice to type
`/effort medium`.

Below it, say briefly what `audit_status.py` shows now, which row you recommend, and
which model you are. If another model or effort fits better, name it; the owner changes it with
`/model` and `/effort`. Then go on with the part that fits. If it shows "Ideas for later" and no saved suggestion, show the output of
`audit_status.py --suggestions`, too: the owner may answer as in step 3 of `apply.md`, or go on. With `audit`, `project` or `improve`, leave the table out.

Never recommend Fable: the owner does not have it.

## Which part to follow

Start every run with:

```bash
uv run python3 kamma/improve/scripts/audit_status.py
git status --short -- kamma/improve/log.md kamma/improve/ideas.md kamma/improve/suggestions
```

| The owner types | What the two commands show | Read and follow |
| --- | --- | --- |
| `/pipeline-improvement audit`, or `audit 10` for ten scripts | does not matter | `kamma/improve/audit.md` |
| `/pipeline-improvement project`, or with a chain or own words: `project release` | does not matter | `kamma/improve/project.md` |
| `/pipeline-improvement improve` | does not matter | `kamma/improve/improve.md` |
| `/pipeline-improvement` | saved suggestions, a line "Leftover", or a file from the second command | `kamma/improve/apply.md`, and nothing below |
| `/pipeline-improvement` | none of these | "One by one", steps 1 to 6 below |

A line "Not tested yet" means that an audit was interrupted. It blocks nothing here, but (not with `project`) tell the
owner: `/pipeline-improvement audit` on Opus, effort max, finishes it.

A line "Lessons about this skill" that recommends `improve` is only a hint: tell the owner in one
sentence and go on with what they asked for, without waiting for an answer.

A line "Not passed on to the other skill: <commit>" means that a change of this skill was forgotten. Do
step 7 of `improve.md` for it before this run ends, without asking, and name it in the next commit
of the run: `Sibling: sent, also <commit>`, or `Sibling: nothing for <commit>, <why>`. "Waiting in the other
skill" needs nothing here: the next `improve` there handles it.

In all parts, commands run from the root of the repo. In commits and test runs, write every file name
out, without variables, wildcards or folders. If a file or an output comes back cut, read it in
smaller parts, until you have seen every line.

## Lessons about this skill

As soon as something goes wrong because of the skill itself, write it down, then go on with the run:
it may be interrupted later. At its end, check that nothing is missing. Something went wrong if a step
was unclear or wrong, a command failed as it is written, a program in `kamma/improve/scripts/` gave a
wrong answer, you had to take a detour, or the owner corrected you. Add one line for each to
`kamma/improve/lessons.md`, which appears with the first one:

`- <date>, <file>, <step>: <what happened>. Better: <what should change>`

- Write only what really happened in this run, no wishes of your own. If nothing went wrong, write nothing.
  Two exceptions: lines with `from <repo> <commit>` come from the other skill (`improve.md`, step 7), and
  lines with `wish` from the owner (last point).
- If it gave a wrong result or could destroy work, begin with `- serious, <date>, ...`, and tell the
  owner at once.
- If the same lesson stands there already, add `, again <date>` at its end. It counts once more.
- If `audit_status.py` recommends `improve` after you have added a line, say so in your report, in one
  sentence. An uncommitted `lessons.md` stops nothing: it goes into the next commit of the skill.
- A fault in a script under review is no lesson: it belongs to its review or to `ideas.md`.
- Never change the guides or the programs of the skill during a run. That is done with
  `/pipeline-improvement improve`, by Opus and with the owner's approval. If the owner asks for such a
  change in another run, remind them of this, because the system is easy to forget: first suggest to save it
  for the next `improve`, as `- <date>, wish, <file>: <what the owner wants, and why>`. Only if they then clearly
  say "do it now", change it at once. Then steps 5 and 7 of `improve.md` count for that change, too,
  and its commit has the line `Sibling:` of step 6.

---

## One by one

The same review, but together with the owner, one script at a time. A script that was reviewed here
counts as audited. So this part, too, needs a Pro model (Opus). If you are a weaker
model, tell the owner how many scripts wait for the audit, and stop. If they want to go on anyway,
take only one script and end its log line with `-`: then the audit still sees it.

### 1. Read state

`audit_status.py --next` names the script to review. Before you start, tell the owner how many
scripts wait, and that `/pipeline-improvement audit` could go through them without questions.

The verbose decision history lives in `kamma/improve/log.md`; read it only on
demand (e.g. to check a prior precedent), never by default.

### 2. Archive check

Run the zero-LLM archive-check script before any review work:

```bash
uv run python3 kamma/improve/scripts/archive_check.py <file_path>
```

This outputs compact JSON covering:
- **What it does** — docstring / purpose.
- **Where it fits** — what calls it, what it imports. `_find_callers()` already greps
  both the basename and the rel-path repo-wide with `rg` (no language filter), so this
  already covers shell scripts, CI configs, Makefiles and the guides in `kamma/` — no
  separate manual cross-check grep is needed. `UNKNOWN` means that the search failed: then
  search yourself.
- **Current status** — size, registry membership, test presence, entrypoint.

This summary is **reused verbatim** as the "What it does" block in the step 4 output
template — do not re-derive it.

Then present the summary to the user with a recommendation (Improve or Archive, derived
from the callers/registry/breakage findings above) and ask the user to reply `improve`
or `archive`:

> **Proceed with improvement, or retire the file?**
> - **Improve** — continue with the full review below.
> - **Archive** — delete the file (git keeps it), update the log, end session.

Do not run the second-opinion review until the user has chosen Improve — on Archive,
no API call is made.

**If the user chooses Archive:**

1. Search the repo for the file name once more. Any live use: stop and tell the user.
2. Run `git rm <source>`. Git history keeps the file; there is no archive folder.
3. If the file has its own entry in `kamma/upstream_sync/registry.json`, remove it.
   Then run `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`: it reports a
   listed path that no longer exists.
4. Append the log line `archived` (format: step 5).
5. Stage the registry update and the log update:
   `git add kamma/upstream_sync/registry.json kamma/improve/log.md`
   (`git rm` in step 2 has already staged the deletion).
6. Show the proposed commit message:
   ```
   pipeline: archive <file>

   - <one-line reason>
   ```
   State the recommendation to commit and ask the user to reply `yes` or `no`.
7. If **yes**: run `git commit -m "<message>" -- <the changed and deleted files>` (no heredoc —
   user runs Fish shell). The file names keep out what other sessions have staged.
8. Output exactly:
   > **Retired.** `<source>` is deleted; git history keeps it. <n> scripts still wait.
   > Start a fresh session and run `/pipeline-improvement` to continue.
9. **Stop. Do not proceed to the review steps.**

**If the user chooses Improve:** continue to step 3.

---

### 3. Review forward

Review the scripts in the order in which `audit_status.py --next` names them.
For each script:

**a. Read the file** (and any files it imports from this repo). If `--next` shows a version that was
audited before, start with `git diff <that version> <version>`: only these changes and what they
touch need a review.

**b. Review across all five angles:**

1. **Role** — what does this script do? Does it do exactly that and no more?
   Does its name match its actual job?

2. **Project fit** — does it follow project conventions (modern type hints, pathlib.Path,
   no sys.path hacks, icecream for debugging, uv for deps)? Is there overlap with other
   modules that suggests better reuse? Console output must go through the printer module
   (`from tools.printer import printer as pr`) — convert any raw `rich.print` / `print()`
   to the matching `pr.*` method (`pr.red`, `pr.green`, `pr.cyan`, `pr.white`, `pr.amber`,
   `pr.yellow_title`, etc.). The printer wraps rich internally and also writes a structured
   TSV line to the build log, which raw prints bypass. Keep any rich-markup escaping intact,
   since `pr.*` still feeds rich underneath.

   **Bash scripts:** never use `echo` for terminal output. All output must go through
   `tools/ask.py`. Colors: `red`, `green`, `yellow`, `blue`, `magenta`, `cyan` (default), `white`.
   - Statements (no pause): `uv run tools/ask.py --print [-c <color>] "message"`
   - Interactive prompts (single keypress, `q` aborts): `answer=$(uv run tools/ask.py [-c <color>] "question?")`

3. **Dependencies** — what does it import? Are all imports used? What does it call, and
   what calls it? Are any dependencies stale, redundant, or pointing at the wrong
   abstraction? Check for dead code revealed by tracing the call graph.

4. **Quality** — needless complexity, missing type hints, obvious simplifications,
   unused variables, redundant logic, anything that would make a reader pause.

5. **Approach** — is there a significantly simpler or more elegant way to achieve the
   exact same result? Only raise this when the gain is substantial (e.g. hand-rolled loop
   → stdlib one-liner, 50 lines → 10, custom parser → existing utility). Do NOT raise
   for marginal style differences. If the user approves, implement it in this same session
   alongside the other changes. Surface it in the summary with both the benefit and the
   drawbacks — the user decides case by case. If there is any risk of subtle behaviour
   change, that is a drawback and must be stated.

**c. Dynamic pattern guardrails — these are NOT dead code:**
- SQLAlchemy `@cached_property` helpers
- JSON `*_pack` / `*_unpack` patterns
- Flet event handlers and callbacks
- Functions dispatched via config flags (`config_read` / `config_test`)
- `uv run -m` entrypoints and CLI main blocks

**d. Decide:**
- **Clean** → log it as `passed` (step 5). Continue to the next script.
- **Needs a change** → stop. Do not review further. Go to step 4.

### 4. Present all changes for this file

Now that a change is needed, run the second-opinion review (substitute the actual
file path for `<file>`):

```bash
uv run python3 kamma/improve/scripts/second_opinion.py --approach-only <file>
```

`--approach-only` is the default — it only flags a significantly simpler approach and
skips style/type-hint/naming commentary, matching what actually gets accepted (see
`log.md`). If this file's own Step 3 review judged its logic unusually complex (not
just a style/convention issue), the agent may instead run the full review as an
explicit opt-in:

```bash
uv run python3 kamma/improve/scripts/second_opinion.py <file>
```

The review goes through `tools/ai_manager.py`'s `AIManager`, not a direct `agy` CLI
call. It asks only the models under `grounded_models` in `tools/ai_models.json`, in the
order listed there. With one model in that list there is no fallback. To add or change
models, edit that list.

If the output ends with "All AI providers failed" (the exit code is 0 all the same), go on without it
and do not wait for a quota. Write in the last line of the template, instead of the cross-check:
*Reviewer cross-check: not available, <status_message>.*

Validate every finding from whichever model responded against the actual code.
**Do this validation silently / internally — it is your reasoning, not the
report.** Keep the conclusion for each (kept / rejected) but do NOT make the
adjudication of the reviewer the narrative. The user has no context for "this one
sticks, this one doesn't" before they even know what the findings are.

#### Output template — use this EXACT structure, in this order, every time

> **Mandatory:** Write the complete summary below — all sections, including Approach
> suggestion and Decisions — before presenting the approval block. Do not show the
> approval options until every applicable section is written.

Lead with conclusions the user can act on. The reviewer cross-check is an audit
footnote at the very bottom, never the opening.

```
## <path>

**What it does:** <reuse the summary written in step 2 — do not rewrite it.>

### Proposed changes
Grouped by theme (e.g. Type safety · Dead code · Consistency · Simplification).
For each: one line — WHAT changes and WHY. No reviewer back-and-forth here.
- <change> — <why>
- <change> — <why>

### Diff
<a single fenced diff covering every change to this file.>

### Not changing
Compact. One line each. Out-of-scope items and anything below the change bar.
- <thing> — <one-line reason>

### Approach suggestion *(omit entirely if none)*
- **What:** <one sentence on the simpler/more elegant approach and the gain>
- **Drawbacks:** <risk of behaviour change, migration cost, readability tradeoffs, anything that could go wrong>

### ⚠️ Special attention — required decisions *(omit entirely if none)*
Items the user MUST decide before work begins. List every genuine either/or choice
that changes what gets written. If this section exists, the user must respond to
each item before `approve` is accepted.
See "Highlighting decisions" below for how to surface these.

---
*Reviewer cross-check (<model>): agreed on <n> (<short list>); raised <m> I did
not apply — <one compressed clause each>.*

---

**STOP. Only show these options after ALL sections above are written.**

**`1` / `approve`** — apply the proposed changes only (no approach rewrite). Tests first, then edits, then commit.
**`2` / `approve all`** — apply proposed changes AND the approach suggestion (if one was listed above). Tests first, then edits, then commit.
**`3` / `skip`** — log `skipped` with the reason.
**`4` / `defer`** — save it as a suggestion for later: set up the workbench of
  `kamma/improve/audit.md`, follow its steps 2 and 7, its part "Tests and gate" and step 9 yourself,
  and propose the commit of its files.
```

#### Highlighting decisions — make choices impossible to miss

A wall of terminal text buries the one thing the user must act on. So:

- If there is a real either/or decision (e.g. "make the cache deterministic but
  change stored output?  yes / no"), present an inline recommendation with the
  concrete options spelled out — give the context and offer the choices. Do not
  bury it in prose.
- If a decision is better left inline, mark it with a leading **`⚠️ DECISION:`**
  so it stands out in the scroll. Never phrase a decision as a buried sentence.
- The final approve / skip / defer prompt is itself a decision: put it last, on its
  own, clearly separated — never trailing a paragraph.

### 4b. Write tests — golden master FIRST, then edit

**Order is not optional. Do these in sequence. Do NOT touch the source file until
step 3 passes against the current, unedited code.**

A characterization test is worthless if written after the change — it would just
freeze whatever the edit produced. The whole point is to freeze the CURRENT output,
then prove the refactor reproduces it. Capture first, edit last.

```
Step 1: capture fixtures from CURRENT code   (source UNCHANGED)
Step 2: write test, run it GREEN             (source UNCHANGED)
Step 3: apply the approved source edits      (source CHANGED)
Step 4: run the pre-commit gate              — tests must still pass
Step 5: run the script live                  — smoke-test the real execution path
```

For a deliberate behaviour change (e.g. fixing a buggy regex): first prove the change
is byte-identical on real data where possible (scan the db), then freeze the OLD
behaviour for the unchanged cases and add explicit literal cases that lock in the NEW
intended behaviour, documenting in the test why old != new.

Tests cover **function outputs and data transformations** — not DB writes, not file I/O.
SQLAlchemy and stdlib are trusted. Test the logic that is specific to this file.

#### Step 1 — Capture fixtures from the CURRENT code (before any edits)

Do this before touching the source file. Run the function under test against real DB data
and save the output as a JSON fixture file alongside the test:

```
tests/<mirror-path>/test_<name>_fixtures.json
```

Use `uv run python3 temp/<descriptive_name>.py` to:
1. Query real headwords / records from `dpd.db` that cover every branch in the code.
2. Run the current function on each one (bypassing `__init__` with `object.__new__` if needed).
3. Dump `{key: {input_params, output}}` to the fixture file with `ensure_ascii=False`.

The existing DB output is user-confirmed correct. The fixture file freezes it. Tests then
assert the refactored code produces byte-identical results — if a change silently alters
output, a test will catch it.

#### Step 2 — Write the test file

Rules:
- No mocks. Ever. Use real data — real DB records, real files.
- Load fixtures with `json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))`.
- Use `object.__new__(ClassName)` to bypass heavy `__init__` and set only the attributes
  the function under test actually reads.
- Cover every branch: each code path needs at least one real-data case.
- Test directory mirrors source: `scripts/export/foo.py` → `tests/scripts/export/test_foo.py`
- One test file + one fixture file per script reviewed.
- After writing, run the pre-commit gate against the test file:

  ```bash
  uv run python3 kamma/improve/scripts/precommit_gate.py <test file> --test <test file>
  ```

  Confirm all pass **against the unedited source**. Do not give the source to the gate yet:
  the gate also repairs the files that it is given.
- Include both the test file and the fixture file in the commit.

#### Step 3 — Apply the approved source edits (only now)

The test is green against the current code. Now apply the changes from step 4.

#### Step 4 — Re-run the pre-commit gate

Run the pre-commit gate again on BOTH the edited source and the test file:

```bash
uv run python3 kamma/improve/scripts/precommit_gate.py <source file> <test file> --test <test file>
```

For a behaviour-preserving refactor the test must still pass unchanged. For a
deliberate behaviour change, only the cases you explicitly updated to the new behaviour
may differ — everything else stays byte-identical.

#### Step 5 — Run the script live (smoke test)

After the gate passes, run the actual script to verify the real execution path works.

**Check for an entry point** — does the file contain `if __name__ == "__main__"` or a
bare `main()` call at module level?

- **Yes → run it:** `uv run python3 <file>`
  Note: Anki scripts require Anki to be **closed** — they write directly to the collection file.
  - Exit 0 with expected-looking output → pass. Proceed to commit.
  - Non-zero exit or traceback → **stop.** Do not suggest the commit. Report the
    error and wait for a fix before logging the change.
  - Script exits 0 but output looks clearly wrong → flag it; the unit tests passed but
    the live run exposed a problem. Investigate before committing.

- **No (support module / library with no entry point)** → skip and note:
  `"no entry point — live run not applicable."`

**Long-running scripts** — if context shows the script loops over the full DB or
compiles Go, warn the user before running: `"this may take several minutes — run live?"`
and wait for confirmation before executing.

After a successful live run (or a confirmed skip):

1. Add the log line `changed` (step 5) and stage all changed files:
   ```bash
   git add <source file> <test file> <fixture file> kamma/improve/log.md
   ```

2. Show the proposed commit message:
   ```
   refactor: <short description>

   - <bullet per distinct change>
   - add test: tests/<mirror-path>/test_<name>.py
   ```
   State the recommendation to commit and ask the user to reply `yes` or `no`.

3. If **yes**: run `git commit -m "<message>" -- <the changed and deleted files>` (no heredoc —
   user runs Fish shell). The file names keep out what other sessions have staged.

4. After the commit (or if declined), **stop immediately.** Do NOT ask about the next script.
   Output exactly:
   > **Done.** <n> scripts still wait. Start a fresh session and run `/pipeline-improvement` to continue.

### 5. Update the log

If something went wrong with the skill itself, add it to `kamma/improve/lessons.md` now ("Lessons about
this skill" above), and name this file in the commit, too.

After every decision, append ONE terse line to `kamma/improve/log.md`:

`YYYY-MM-DD | <path> | <result> | <one concise clause> | <version>`

| Result | When | Version |
| --- | --- | --- |
| `passed` | reviewed, nothing to change | the reviewed one |
| `suggested` | the audit saved a suggestion, one line for each patch | the one that the patch leads to; `-` for an archive |
| `changed` | changed one by one | the new one: `git hash-object <path>`, 10 characters |
| `skipped` | the owner does not want the change | the reviewed one |
| `kept` | the owner does not want to archive the script; it now waits for a normal review | `-` |
| `dropped` | the owner does not want an idea from `ideas.md` | `-` |
| `archived` | archived one by one | `-` |

- The clause of `passed`, `suggested` and `changed` ends with the reviewer: `..., by <your model name>`.
- **Never write a version that Opus has not reviewed or made.** A script is not
  offered again as long as its present version stands in one of its lines.
- The full rationale already lives in the commit message — do not duplicate it here. Keep the log a
  thin index, not a second changelog.

### 6. Nothing left

If `audit_status.py --next` prints "Nothing waits.", report: **"All our scripts are reviewed in their
present version."** Name those that the status shows as "In work": they come up after their next
commit. There is nothing to reset: a script comes back by itself when it is new or has changed.

---

## Scope rules

- All genuine changes to a file in one pass. This file won't be seen again for months.
- Never touch files outside the script being reviewed, its tests and its description in
  `registry.json`.
- Never refactor for its own sake. The bar for a change is: a reader would pause here,
  or the code actively violates a project convention.
- Clean files get a one-line log entry and nothing else. That is a good outcome.
- This skill stages and commits on approval but never pushes.
