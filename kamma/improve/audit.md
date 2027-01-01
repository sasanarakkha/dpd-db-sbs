# Audit

Part of the skill `/pipeline-improvement` (`kamma/improve/pipeline.md`), started with `audit`.

For a time when the owner has allowance to spare but no time for questions. Go through the waiting
scripts, all of them or the given number, and save what should change, finished and tested. Later
the owner goes over it with a weaker model (`kamma/improve/apply.md`), which only applies what is
saved.

This part needs Opus, effort max. Begin with one line to the owner: which model you are, your effort
if you can see it, and how many scripts wait. If you are a weaker model, say so and stop. If only the
effort is lower, or you cannot see it, recommend max in the same line and go on.

## Who does what

| Who | What |
| --- | --- |
| You (Opus, effort max) | Read every script yourself, decide what should change, and make the change. Check what a helper brings back. Only you write `log.md`, `ideas.md`, `lessons.md` and the `<name>.md` files. |
| Sonnet, effort medium | "Tests and gate" below, for about five scripts in one go, and changes that are the same in many places. |
| Opus, effort medium | One precise question that needs thinking, but not the whole picture: does this change break one of its callers, why does this test fail? |

- A helper (a subagent; in Claude Code the tool `Agent`) knows nothing when it starts, and uses about
  46,000 tokens before its first step (measured in December 2026). So give it several scripts at
  once, or a question for which you would have to read more than about ten files. Everything smaller
  costs less if you do it yourself.
- Set the model and the effort in the call, and never start a copy of yourself (`fork`).
- Only one at a time works in the workbench, the helper or you. Wait for its report.
- If a helper stops early, let the same one go on. If that does not help, or if your program has no
  helpers, do its part yourself. In another program, take models of the same rank.

## Rules for everyone who works here

- Ask nothing. In the repo itself, write only to `log.md`, `ideas.md`, `lessons.md` and `suggestions/` in
  `kamma/improve/`, and commit nothing.
- Everything else happens in the workbench, a second copy of the repo in `temp/pipeline_audit/`.
  Run its Python with `uv run --directory temp/pipeline_audit ...`. Never copy `config.ini` or `.env`
  into it: without keys nothing can be sent by mistake. Another file that git does not hold but a
  test needs: `cp -Rc` (`tests/__init__.py`, for example, if pyright does not find what a test imports
  from another test). If you have changed something in its copy of the database, renew the copy
  afterwards: `cp -c dpd.db temp/pipeline_audit/dpd.db`.
- Commands run from the root of the repo. Never `cd` into the workbench: the session stays there, and
  what you then write to `kamma/improve/` is lost with the workbench. In test runs, write every file name out, without variables,
  wildcards or folders. If an output comes back cut, read it in smaller parts.
- Do not run the scripts under review, not even in the workbench: many write to folders outside the
  repo. (You may start one that, as its code shows, only reads.) Call single functions instead. A test
  may run a shell script only with a temporary `HOME` and harmless stand-ins for the commands that
  write or send (`git`, `curl`), as in `tests/scripts/bash/test_pali_vocab_push.py`.
- One suggestion changes one script, its tests and, if there is one, its description in
  `registry.json`. Names that other files use stay as they are. An improvement that needs other files
  too, or a fault that you notice in another script, becomes one line in `kamma/improve/ideas.md`, so
  that the owner sees it later:
  `- <date>, <path>: <what should change in which files, and what it gains>`
  Before you write one, search this file and `log.md` for the path. Do not repeat an idea that is
  there already or that the owner dropped. (A helper puts it into its report instead.)
- Wrong rows in the data that you find on the way become one line there, too. It stays until they are
  corrected with `/edit-db`:
  `- <date>, data <table>.<column>: <the ids, and what is wrong in them>`
- Steps 2 to 5 of "One by one" in `pipeline.md` are used here where they are named, but without their
  questions to the owner, and without the second opinion of step 4.
- What goes wrong because of this skill itself goes into `kamma/improve/lessons.md` at once ("Lessons
  about this skill" in `pipeline.md`). (A helper puts it into its report instead.)
- Every script ends with a log line or a suggestion before the next one starts. So the audit may be
  interrupted at any time, and the same command continues it.
- After a summary of the conversation, read this file again.

## Set up the workbench, once

Only one audit can run at a time. If `temp/pipeline_audit` exists already, this shows whether another
session is working there:
`find temp/pipeline_audit .git/worktrees/pipeline_audit kamma/improve/log.md -mmin -30 | head -1`
If it prints a file, tell the owner and wait for their word. If it prints nothing, that audit was
interrupted: `git worktree remove --force temp/pipeline_audit`. Nothing is lost, because finished
results are already in `kamma/improve/`. Then:

```bash
mkdir -p kamma/improve/suggestions
git worktree add -q -f --detach temp/pipeline_audit HEAD
cp -c dpd.db temp/pipeline_audit/dpd.db
uv sync --directory temp/pipeline_audit --all-groups
```

## For each script

1. **Next script.** `uv run python3 kamma/improve/scripts/audit_status.py --next` prints its
   `<path>`, its version, the version that was audited before, and the `<name>` of its suggestion
   files. "Nothing waits." means: go to step 8. If it names the script that you have just finished:
   with another version, somebody has changed it meanwhile, so do it again; with the same version,
   your log line or your file is wrong (`audit_status.py` names an invalid file).
2. **Clean workbench.** The last command must print the same version (its first 10 characters). If
   not, go back to 1.

   ```bash
   git -C temp/pipeline_audit checkout -q -f --detach "$(git rev-parse HEAD)"
   git -C temp/pipeline_audit clean -fdq
   git -C temp/pipeline_audit rev-parse HEAD:<path>
   ```

3. **Facts.** Run `archive_check.py` as in step 2 of `pipeline.md`. Read the earlier decisions:
   `grep -F '<path>' kamma/improve/log.md`. Do not suggest again what the owner skipped, and do not
   suggest to archive what they kept. If `--next` names an older suggestion, read it: its last
   section says why it came back, or what the owner wants instead. Then delete its patches. Its `.md`
   stays until step 7 replaces it, so that nothing is lost if you are interrupted.
   If `kamma/upstream_sync/registry.json` describes the script (`"<path>": {`), read its
   `local_changes` and `watch_for`: the next sync with upstream relies on them.
4. **No live use any more** (nothing except its tests imports or starts it, and the owner has no
   reason to start it by hand, or what it needs does not exist any more): write a suggestion with
   `Kind: archive` (see "The suggestion file") and its log line, and take the next script. If it is
   only parked, for example because its call is commented out, review it, and say so in the summary.
5. **Review** the script as in step 3 of `pipeline.md`, a to c.
6. **Nothing worth a change**, also if only the older suggestion was wrong. Here the bar is higher than
   in `pipeline.md`: save a change only if the owner or a reader notices something, that is a wrong
   result, lost data, clearly faster, or much less code. Pure style, or a fault that never occurred in
   the data (look there), is not enough. Add the log line `passed` with the version (format: step 5 of
   `pipeline.md`) and one sentence on what you left, delete the older suggestion, and take the next
   script.
7. **The change.** Edit `temp/pipeline_audit/<path>`. If a sentence in its description in
   `registry.json` becomes wrong, correct it there, too. Repair what the four checks report, old
   faults as well (a shell script needs only `bash -n`), and save the change. No change may make an
   error quieter: a step that stopped the script before must still stop it.

   ```bash
   uv run --directory temp/pipeline_audit ruff check --fix <path>
   uv run --directory temp/pipeline_audit ruff format <path>
   uv run --directory temp/pipeline_audit pyright <path>
   uv run --directory temp/pipeline_audit --with pyrefly pyrefly check --min-severity warn --ignore untyped-import <path>
   git -C temp/pipeline_audit diff --quiet || git -C temp/pipeline_audit diff --full-index > kamma/improve/suggestions/<name>.patch
   git hash-object temp/pipeline_audit/<path> | cut -c1-10
   ```

   (For a script in `gui2/` or `tests/`: `pyright --project /dev/null <path>`, because the project
   settings leave these folders out.)

   Then write the whole `<name>.md` with the line `Tested: no, <version>`, which is the version that
   the last command has printed. Its section "Tests" names every case that has to be tested. Take the
   next script.

   **A real choice for the owner** (another approach, or changed behaviour that they may not want):
   this patch holds what you recommend. For every other way, change the workbench again and save the
   whole difference in the same way as `<name>.A.patch` (then B, C), with its own version in the line:
   `Tested: no, <version>, A <version>`.

   **The same change in many places** (`print` to `pr`, for example, where it belongs to a change that
   counts): do not make it yourself. Write no
   patch and only `Tested: no`. "Proposed changes" gives the rule and the exceptions.
8. **Tests and gate**, when `--next` shows "Not tested yet: 5" or more, when nothing waits any more, or when
   the number is reached. `audit_status.py` names them, also those of an interrupted audit. A single
   one you do yourself. Otherwise start one Sonnet helper with this order:

   > You help with an audit of scripts in the repo `<root>`. Read `kamma/improve/audit.md`: "Rules for
   > everyone who works here" and "Tests and gate". Do what the second one says for these scripts:
   > `<paths>`. The suggestions are in `<root>/kamma/improve/suggestions/`. Then report as it says at
   > its end. Do not start helpers of your own.

9. **Check and save** every suggestion that the helper has finished:
   - `grep -A1 '^diff' kamma/improve/suggestions/<name>.patch` shows, after the two dots, the version
     that the patch leads to. If it begins like the one in the line `Tested:`, the script is exactly
     what you made. If not, read the patch.
   - Read the tests: would they fail if the change were wrong?
   - Does it alter behaviour, write to the database, to Anki or to another repo, or change more than
     about 50 lines? Then let one Opus helper try to break it, together with all others of this kind:

     > You help with an audit of scripts in the repo `<root>`. Read `kamma/improve/audit.md`, "Rules
     > for everyone who works here", then these suggestions with their patches: `<files>`. For each of
     > them: in which real case is the result with the patch worse than without it, or not what the
     > text promises? Does a caller break? Look at every caller and at the real data. The tests pass, so
     > look for what they cannot notice. You may try things in the workbench, but change nothing in
     > `kamma/improve/`. Before each suggestion, make the workbench clean with the two commands in step
     > 1 of "Tests and gate". Only then it shows the script without the patch. `<name>.tests.patch` goes
     > in before `<name>.patch`. Report only what you have shown, with `file:line`, in at most 15 lines.
     > Do not start helpers of your own.

     What it reports is a claim. Check it before you change anything.
   - Add the log line `suggested` with the first 10 characters of that version, and one more for each
     option: only exactly this file will count as audited. Then delete the line `Tested:` in
     `<name>.md`. From now on the owner sees the suggestion.

   **Something has to be corrected**, because a helper could not finish or has found a fault: do
   "Tests and gate" for it yourself, and correct your change or the expected result as soon as both
   patches are in the workbench. Most of the tests are already written. Then write the new version
   into the line `Tested:`. Or give it up: delete its files, and go on as in step 6.
   Then take the next script.

## Tests and gate

For the helper, or for you if there is none. Do this for every script of the order, one after the
other. `<name>` is its path with `__` for every `/`. Its files are in `kamma/improve/suggestions/`.

1. **Read** `<name>.md`, the script, its present tests, and once, in `kamma/improve/pipeline.md`, the
   steps 1 and 2 of "4b. Write tests". Then make the workbench clean:

   ```bash
   git -C temp/pipeline_audit checkout -q -f --detach "$(git rev-parse HEAD)"
   git -C temp/pipeline_audit clean -fdq
   ```

   Does `<name>.tests.patch` exist already? Then this was begun before. Put these tests in, and add to
   them instead of writing new ones, because the saved change may be built on them:

   ```bash
   git -C temp/pipeline_audit apply ../../kamma/improve/suggestions/<name>.tests.patch
   git -C temp/pipeline_audit add -A
   ```

2. **Tests first.** Write the tests in the workbench. They cover the cases that the section "Tests" of
   `<name>.md` names, and every branch that the change touches. The script is still unchanged, so each
   of them expects what it does today. A case that can only pass with the change comes in step 3. Run
   the gate on the script's own test file until PASS: the gate also repairs the files that it is given,
   and the script must stay unchanged for now. These rules count before those of "4b":
   - The tests must not depend on `dpd.db`, `config.ini` or today's date, because they run again in the
     repo and on GitHub. GitHub also lacks some programs of this computer, for example `rg`: there such
     a case is left out (`pytest.mark.skipif`).
   - Stand-ins are allowed for what the owner types, for the clipboard and for the network, but not for
     data.
   - If the change touches what is written to the database, one test writes to a small real one in
     memory and reads it back, as in `tests/test_delete_empty_sbs_rows.py`: a stand-in does not notice
     when nothing is saved.
   - A fixture file is needed only for functions that work on database records. The script that makes it
     belongs in the workbench's own `temp/`, which git ignores.
   - If the change touches how the script reacts to an error, one test lets that step fail and checks the
     exit code. A test that only searches the text of the script does not count.
   - For a script that works on files, test what it reads and writes, with small files in `tmp_path`.

   Then save the tests. If the present tests are enough and pass the gate as they are, there is no tests
   patch.

   ```bash
   uv run --directory temp/pipeline_audit python3 kamma/improve/scripts/precommit_gate.py <test file> --test <test file> \
     && git -C temp/pipeline_audit add -A \
     && git -C temp/pipeline_audit diff --cached --full-index > kamma/improve/suggestions/<name>.tests.patch
   ```

3. **Then the change.** Apply the patch. (If only its part for the test file does not fit any more,
   leave that out with `apply --exclude=<test file>`, and make it again by hand.) If there is no patch,
   make the change as "Proposed changes" describes it, and nothing else. A test case whose result
   changes on purpose is changed now, not before.
   Run the gate until PASS. Before `--test` stand the script and its own test file, after `--test` all
   test files that the section "Tests" names (for a shell script: `bash -n`, and the gate without the
   script). In the script you may repair layout and type hints, nothing else. In its own test file, also
   in tests that were saved before, you may repair everything except the expected results. If the change
   touches `registry.json`, run `kamma/upstream_sync/scripts/validate_registry.py` in the workbench, too.
   Then save the patch again: now it holds the script and the tests that belong to the change.
   The three commands are joined, so that a failed one never overwrites the saved patch. After a
   repair, repeat them without the first.

   ```bash
   git -C temp/pipeline_audit apply ../../kamma/improve/suggestions/<name>.patch \
     && uv run --directory temp/pipeline_audit python3 kamma/improve/scripts/precommit_gate.py <path> <test file> --test <test files> \
     && git -C temp/pipeline_audit diff --full-index > kamma/improve/suggestions/<name>.patch
   ```

   For every further patch (`<name>.A.patch`), first take the script back with
   `git -C temp/pipeline_audit restore .` (the saved tests stay), then do the same.
4. **Does it fit into the repo?** `cat <name>.tests.patch <name>.patch | git apply --check` (with
   their folder; without the first one if it does not exist; each option for itself) prints nothing,
   and every command under "Checks before applying" gives the stated result.
5. **Something is not as expected:** the unchanged script gives another result than `<name>.md` says,
   or the gate fails for a reason that you may not repair. Do not bend the test, and do not repair the
   script. Keep the output for the report, and go on with the next script.

Leave `<name>.md`, `log.md`, `ideas.md` and `lessons.md` as they are. Report at the end, in at most five lines for
each script: finished or not; what the gate printed before and after the change; the test file and the
number of its cases; what you changed in the script itself; what surprised you. Then, once for all scripts: what was
unclear or wrong in this guide, and which command failed as it is written.

## When the audit is finished or the number is reached

`audit_status.py` names nothing as "Not tested yet". Remove the workbench
(`git worktree remove --force temp/pipeline_audit`).
Check that `kamma/improve/lessons.md` has everything that went wrong with the skill itself, also from
the reports of the helpers, and run `audit_status.py` once more.
Report in plain English how many scripts were audited, passed, got a suggestion, should be archived,
and still wait, with the two or three most important findings and the new ideas. Propose one commit,
`pipeline: save the audit of <n> scripts`, with the files that this command names:

```bash
git status --short -- kamma/improve/log.md kamma/improve/ideas.md kamma/improve/lessons.md kamma/improve/suggestions
```

If scripts still wait, recommend a new session for the next five: in a long conversation every step
costs more.

End the report with this line, and do nothing more before the owner answers:
"The heavy part is done: type `/effort medium` now and keep the model, or open a new session."

## The suggestion file

`kamma/improve/suggestions/<name>.md`. The lines above the first `##` are read by
`audit_status.py`: one line each, with exactly these names. The owner decides by what stands there.

```
# <path>

Version: <the version that was reviewed>
Kind: change
Summary: <one sentence in plain English: what changes for the owner, or "the output stays the same" and what is gained>
Behaviour: same
Live run: none
Option A: <what is different, the gain and the risk>
Tested: no, <the version that the patch leads to>
Audited by: <name, and effort if you know it>, <date>

## What it does
## Proposed changes
## Checks before applying
## Tests
## Live run
## Not changing
```

- **Kind:** `change` or `archive`.
- **Behaviour:** `same` if everything that worked before gives the same result as before; a crash that
  is gone changes nothing for the owner. Otherwise one sentence: what will be different for them.
- **Live run:** `none` if there is nothing to start, or if a run would not reach the change. Otherwise `run`, `ask` or `never`, a comma, and
  what the script writes, sends or deletes. `run`: git or the next run can restore all of it (a plain
  download, too). `ask`: it writes to the database, to Anki or to another repo, sends something, or
  deletes files. `never`: it publishes or pushes.
- **Option:** leave the line out if there is no choice. One line for each further patch.
- **Tested:** the line stands here only from step 7 to step 9. The owner does not see the suggestion
  before it is gone.
- **What it does:** two or three plain sentences for the owner, not the output of `archive_check.py`.
- **Proposed changes, Not changing:** as in the template of step 4 in `pipeline.md`.
- **Checks before applying:** commands, each with the result that must come out. One search for every
  function, constant or option that the patch removes or renames (not for local variables), with the
  files where it may stand (this script, its tests):
  `git grep -n -w -e '<name>' -- ':!kamma/archive' ':!kamma/threads' ':!kamma/improve/suggestions' ':!kamma/improve/log.md' ':!kamma/improve/ideas.md' ':!kamma/improve/lessons.md'`,
  and the same once more with `--untracked` after `-w`: it finds new files, but leaves out tracked ones
  that `.gitignore` covers.
  For every function of another file that the script newly uses:
  `git log --oneline <present commit>.. -- <that file>` prints nothing. If neither applies: `None.`
- **Tests:** the test files for the gate: first the script's own, then those of the files that import
  it, and every other test that names it (`git grep -l '<file name>' -- tests`). Then the cases, one
  line each: what goes in, what comes out today, and what comes out after the change if that is
  different. If the script's own test file is not in `.github/workflows/fork_checks.yml` and needs no
  database, `config.ini` or submodule, write: "add <test file> to fork_checks.yml".
- **Live run:** the command, how long it takes, what must be closed or reachable, which files it
  writes, and how a good result looks.
- **For `Kind: archive`** only Version, Kind and Summary are needed above. There is no patch; the log
  line `suggested` ends with `-`. "Proposed changes" gives the evidence, every file to delete (the
  script and its tests), and every line to remove elsewhere: its own entry in `registry.json` (an
  entry for the whole folder stays) and its test in `.github/workflows/fork_checks.yml`. "Checks
  before applying" has the search which shows that nothing uses it.
