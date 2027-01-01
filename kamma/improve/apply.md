# Apply saved suggestions

Part of the skill `/pipeline-improvement` (`kamma/improve/pipeline.md`): for the suggestions that an
audit has saved in `kamma/improve/suggestions/`, and for what an interrupted run has left behind.

A Fast model (Sonnet) is enough for this part; effort medium is only suggested. The thinking is done: apply what is saved and invent
nothing. After a summary of the conversation, read this file again.

Every commit here names its files, because other sessions may have staged theirs: `git add <files>`
(not for files that `git rm` has deleted), then, as a command of its own,
`git commit -m "<message>" -- <files>`. Leave the files of other sessions alone. Nothing is pushed.

1. **Not committed yet?** If this command names files, say so above the list: the owner's answer
   covers this commit, too. It comes before everything else: `pipeline: save the audit`.

   ```bash
   git status --short -- kamma/improve/log.md kamma/improve/ideas.md kamma/improve/lessons.md kamma/improve/suggestions
   ```

2. **Show** the output of `audit_status.py --suggestions` as it is. Below it, say: "Each entry is a
   recommendation of the audit, finished and tested", and name the answer that you suggest (not for the
   ideas). Then one sentence on what an approval covers: the tests, the change, the live run, and one
   commit for each script, which also removes its saved files. Then one line with the answers that this
   list allows, with its own numbers, and wait. For example:
   "`1 3 5` or `all ready` · `4A` for its option A · `5 no run` · `show 3` · `back 3, <your wish>` ·
   `skip 3, <reason>` · `keep 6` · `drop 8` · or in your own words"
3. **Record the answers** before you start, because the numbers change with every finished script. They
   mean the list that the owner has seen. If you do not have it any more, show the new one and ask
   again. Say in one line what you understood, each answer with its path (`3 = tools/ask.py: back`),
   and go on without waiting. Write the answers into the files, without a commit of their own: they go
   into the commits of steps 4 and 5. If the run is interrupted, step 1 of the next one finds them.
   - **approved** (`3`; `all ready` is every number under "Ready"): the line `Approved: <date>` below
     `Summary:`, with `, option A` or `, no live run` if that was the answer.
   - **`show`:** show `<name>.md` and its patches, and ask again.
   - **`back`** (not like this, the audit should do it again): change `<name>.md` as under "Came back"
     below, with the owner's words instead of an output.
   - **`skip`** (not wanted, never suggest it again): the line
     `<date> | <path> | skipped | <summary>: <reason> | <version from the file>` at the end of
     `kamma/improve/log.md`. Delete all files of the suggestion.
   - **`keep`** (only under "Archive": do not archive this script): the line
     `<date> | <path> | kept | <reason> | -`. Delete the suggestion.
   - **`drop`** (delete this idea): the line `<date> | <path> | dropped | <the idea>: <reason> | -`.
     Delete its line in `kamma/improve/ideas.md`. An idea has no tested change, so it cannot be
     approved here. If the owner wants it, it becomes work of its own (`/kamma:quick`,
     `/kamma:1-plan`), and is dropped here. An idea that begins with `project <name>` comes from
     `project.md`: use `project <name>` as its path, and if the owner wants it, follow "approved" in step 9
     there instead of writing `dropped`. An idea that begins with `data` names wrong rows: if the owner
     wants them corrected, that is done with `/edit-db`, and then its line is deleted.
4. **Apply** every approved suggestion, one after the other, also those under "Approved, not applied
   yet".
5. **Tidy up.** Delete the files that `audit_status.py` names as leftover (`git rm`). Check that
   `kamma/improve/lessons.md` has what went wrong with the skill itself ("Lessons about this skill" in
   `pipeline.md`; write it there as soon as it happens). A suggestion that came back is no lesson,
   unless this guide was the reason. If the command in step 1 still names files (answers such as `skip`,
   leftovers, lessons), commit them together: `pipeline: record the owner's answers`.
6. **Report** in one line for each script: applied, postponed or came back, and why. Then show the
   output of `audit_status.py`. If suggestions are left, show the new list as in step 2 and wait.

## Apply one suggestion

- `<name>` is the path with `__` for every `/`. Its files are in `kamma/improve/suggestions/`.
- `<tests patch>` is `<name>.tests.patch`. Leave it out where it does not exist.
- `<patch>` is `<name>.patch`, or `<name>.A.patch` if option A is approved.
- `<files>` are the files that these two change
  (`cat <tests patch> <patch> | git apply --numstat` lists them), and
  `.github/workflows/fork_checks.yml` if the section "Tests" says "add ... to fork_checks.yml".
- `<test files>` are the ones that the section "Tests" names. `<test file>` is the first of them, the
  script's own: only this one is checked, the others are only run.

1. **Look, change nothing yet.**
   - `git status --short -- <files>` prints nothing. If it names files, an earlier run may have been
     interrupted here: try `cat <tests patch> <patch> | git apply -R --check`, then the same with the
     tests patch alone. If one of them prints no error, these changes are ours. Take them back (see
     "If something goes wrong") and look again. If files are still named: **postponed**.
   - What the live run needs is there (a closed program, the network), and `git status --short` does
     not name the files that it writes. If not: **postponed**.
   - Every command under "Checks before applying" gives the stated result, and
     `cat <tests patch> <patch> | git apply --check` prints no error. If not: **came back**.
2. **Tests.** `git apply <tests patch>`, if there is one. Then, in any case, the gate without the
   script. It must print PASS while the script is still unchanged:
   `uv run python3 kamma/improve/scripts/precommit_gate.py <test file> --test <test files>`
3. **Change.** `git apply <patch>`. This is the whole edit: change nothing by hand. Then the gate
   with the script, which must print PASS:
   `uv run python3 kamma/improve/scripts/precommit_gate.py <path> --test <test files>`
   For a shell script, run `bash -n <path>` and the gate as in step 2.
4. **Exactly as audited.** The script must be what the patch promises. This must print 1:
   `grep -c "^index .*\.\.$(git hash-object <path> | cut -c1-7)" <patch>`
   If it prints 0, it was the wrong patch, or the gate or another session has changed the file. That
   counts as gone wrong.
5. **Live run**, if its line says `run` or `ask` and the approval does not say `no live run`. Compare
   the result with the section "Live run", and `git status --short` before and after it. What the run
   has changed stays as it is: name it in the report.
6. **Commit**, without asking again. If `fork_checks.yml` is one of the files, first add the test file
   to its list, where it belongs by name. Delete all files of the suggestion, also those of other options
   (`git ls-files -- 'kamma/improve/suggestions/<name>.*'` names them; `git rm -q -f -- <them>`), and name
   them in the commit together with `<files>`. The message (`fix:` if a fault is repaired):
   `-m "refactor: <the summary in a few words>" -m "<the changes>"`. If a live run was left out, the
   second part says "not run live".

**`Kind: archive`:** step 1 with the files that "Proposed changes" names; if an earlier run has
already deleted some of them, go on from there. Delete the files (`git rm`), remove the lines, run
`uv run python3 kamma/upstream_sync/scripts/validate_registry.py`, and commit these files:
`pipeline: archive <file>`, with the reason. The suggestion is deleted in the same commit. The log already has its line from the audit.

**If something goes wrong, do not repair it.** If the files of the suggestion are deleted already, bring
them back first: `git restore --staged --worktree -- <them>`. Keep the output; if a test failed, also the lines of
`uv run pytest -q <test files>` that begin with `E`. Then take back your own changes, and only those.
If `git diff HEAD -- .github/workflows/fork_checks.yml` shows the line for the test file as added,
remove it by hand, because it is in no patch. Below, leave out a patch that is not applied yet. Take
back one after the other, the change first: in one stream, git leaves a new test file behind if the
change edits it, too.

```bash
git reset -q -- <files>
git apply -R <patch>
git apply -R <tests patch>
git status --short -- <files>
```

The last command must print nothing. If it names a file, or a command reports an error, stop and tell
the owner. Never use `git restore` or `git checkout` on the script itself, because another session may
have started to work on it. (For `Kind: archive`: `git restore --staged --worktree -- <deleted files>`,
and put the removed lines back by hand.) Then:

- **Postponed**, if the reason lies outside the suggestion: another session works on the file, a
  program is open, there is no network. The suggestion and its approval stay as they are.
- **Came back**, in every other case. In `<name>.md` set `Version: failed`, remove the line
  `Approved:`, and add `## Came back, <date>` at the end with the step, the output and, if you can see
  it, the reason in one sentence. Commit this file: `pipeline: <path> came back`. The script now waits
  for the audit again.

Go on with the next one.
