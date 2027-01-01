# Improve this skill

Part of the skill `/pipeline-improvement` (`kamma/improve/pipeline.md`), started with `improve`. The
runs have collected lessons about the skill itself in `kamma/improve/lessons.md`. Here they become
better guides and programs, together with the owner. It may start with any number of lessons.

This part needs a Pro model (Opus); effort medium is only suggested. If you are a weaker model, say so and stop. If there are no lessons, say so and stop.

1. **Is the skill free?** An audit that is running reads these files. If `temp/pipeline_audit` exists
   and the command `find` in `audit.md` ("Set up the workbench") prints a file, or if
   `git status --short -- kamma/improve tests/kamma_tests/improve .claude/commands/pipeline-improvement.md`
   names a file other than `lessons.md`, `log.md`, `ideas.md` or one in `suggestions/`, tell the owner
   and wait for their word.
2. **Read** the lessons, `pipeline.md`, `audit.md`, `apply.md`, this file, and the programs in
   `kamma/improve/scripts/` that a lesson names. What earlier runs changed or dropped, and why:
   `git log --grep='^pipeline: improve the skill' --format='%ad %B' --date=short`
3. **Check every lesson.** It is a claim, often from a weaker model. Try it where that is possible, in
   a throwaway copy if it changes anything. Then put lessons with the same cause together and decide:
   - **change:** the fault is real. Look for its cause, and correct or shorten the sentence that misled
     before you add a new one: every line here is read in every run.
   - **done:** the fault is not there any more.
   - **drop:** the guide was clear and the run did not follow it, or the change would cost more than it
     helps. If the same thing comes back, the guide was not clear enough.

   A line with `from <repo> <commit>` is a proposal of the other skill (`/pipeline-improvement` of `dpd-pali-courses` and
   study-tools): `copy` is taken almost as it is, `adapt` needs thought. Read that commit there
   (`git -C ../dpd-pali-courses show <commit>`), and test the change here like any other.
   A line with `answer to <commit>` says that the other skill dropped or changed a proposal of ours, and why. Decide
   whether the reason counts here, too: then it is a change like any other. If not, each skill keeps its own way, and the
   lesson is done. If both cannot be right, ask the owner in step 4.
4. **Show the owner** a numbered list and change nothing yet. For each cause: what went wrong, in plain
   English, and how often; the exact change; what gets better. Below it, the lessons that are done or
   that you would drop, each with the reason. Say that an approval covers the changes, their tests and
   one commit, without a push. Wait for the answer.
5. **Make the approved changes.** For a program, first write a test that fails without the change, then
   change it, then run the gate:
   `uv run python3 kamma/improve/scripts/precommit_gate.py <program> <test file> --test <test file>`
   Run every command that you have changed in a guide, exactly as it stands there. Then, by name, the
   tests `test_audit_status.py`, `test_archive_check.py`, `test_precommit_gate.py` and
   `test_pipeline_improvement_smoke.py` in `tests/kamma_tests/improve/`.
   Run them in the repo itself: a copy lacks `.opencode/`, which git ignores.
   If something fails and you cannot repair it, take back this one change and keep its lesson.
6. **Finish.** Decide first what step 7 will send. Delete the lines of the lessons that are changed, done or dropped. Those without an
   answer stay. Add what went wrong with the skill in this run. Commit, as two commands, `git add <files>` and
   `git commit -m "pipeline: improve the skill (<n> lessons)" -m "<changes; dropped lessons and why>" -m "<sibling line>" -- <files>`.
   Name only your files. The sibling line is `Sibling: sent` or `Sibling: nothing, <why>`. Every commit that
   changes the skill needs it, also outside `improve`: `audit_status.py` names a commit without it in every run.
7. **Tell the other skill**, without being asked. For each change: does it help there? For each proposal from there
   (`from <repo> <commit>`) that was dropped or solved in another way: it must learn why. Add one line for each to
   `../dpd-pali-courses/kamma/improve/lessons.md`, with the commit of step 6:

   - `- <date>, from <repo> <commit>, copy: <what changed and why>` (take it almost as it is)
   - `- <date>, from <repo> <commit>, adapt: <what changed and why>` (it needs thought)
   - `- <date>, from <repo> <commit>, answer to <their commit>: dropped, <why>` (or `changed, <how and why>`)

   Change nothing else there, and do not commit it: the next `improve` there tests it and asks the owner. A proposal
   that was taken as it is needs no line, and an answer gets no answer: so nothing goes in circles.
8. **Report** in one line for each change, name the lines of step 7, show the output of `audit_status.py`, and stop.
