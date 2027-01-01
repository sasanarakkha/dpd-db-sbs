# Check of the fork as a whole

Part of the skill `/pipeline-improvement` (`kamma/improve/pipeline.md`), started with `project`.
It looks at how the parts work together, one chain of work after the other, and changes no script. The result is a short list for the owner.

This part needs Opus, effort max. Begin with one line to the owner: which model you are, your effort if you
can see it. If you are a weaker model, say so and stop. If only the effort is
lower, or you cannot see it, recommend max in the same line and go on.

## Ask first: which part?

If the owner has typed only `project`, ask after the two commands in `pipeline.md`, before any other work, and
wait. Show this list, with the date
of the last line from `grep -E 'project [a-z]+ \| checked' kamma/improve/log.md` for each chain, or "not yet":

> Which part shall I check?
>
> | | Chain | What it makes | Checked |
> | --- | --- | --- | --- |
> | 1 to 7 | <the name> | <from the table "The chains"> | <date, or "not yet"> |
> | 8 | the whole project | all that were not checked in the last 30 days, one after the other | |
>
> Answer with a number or a name, or describe a part in your own words. One chain takes about 500,000
> tokens of the helpers, the whole project about seven times as much. I suggest <number>: <why>.

Suggest the chain that is not checked yet or was checked the longest ago, or the one that has changed most
since then. If the owner has typed more than `project`, that is the answer: do not ask again.

- **A name or a number:** this chain.
- **Own words:** say in one line what you will check, with its first files, and go on.
  - They mean a whole chain: take it.
  - They mean a part of a chain: the first files are those of the part. Leave out of the map what the part
    does not need. Read in step 1 what is known about the whole chain, too.
  - They fit no chain: look for the first files yourself.

  In the last two cases the lines in `log.md` and `ideas.md` get a short new name, such as
  `project release-kindle` or `project class-files`, so that they do not count as a check of the whole chain.
- **The whole project** ("whole", "all", 8): steps 1 to 7 for each chain that was not checked in the last 30
  days. Tell the owner which ones you leave out for this reason; if they want these, too, take them last.
  A chain is finished, with its lines in `ideas.md` and `log.md`, before the next one starts. So the run may be
  interrupted, and the same answer continues it.
  After a summary of the conversation, read this file again. Then look at what lies between the
  chains: what one makes and another needs, and the same work in two chains; and at the scripts that
  belong to no chain (at the end of this file). These findings get the name `project whole`. Then
  steps 8 to 10 once, for everything: one list, the most useful first, at most fifteen; name
  the number of the others, which stay in `ideas.md`.

## What belongs here, and what does not

| Here | In `audit` |
| --- | --- |
| a step that is missing, doubled, in the wrong order, or works on old data | a fault inside one script |
| a result that nobody uses, or that gets lost on the way | slow or unclear code in one script |
| two scripts that do the same work, a script that nobody starts | the tests of one script |
| two ways (GitHub and this computer) that should give the same result and do not | the style of one script |
| a fault that no step notices: the chain ends well, but the result is wrong | |

A fault inside one script is left to `audit`. Only if it makes the result of the chain wrong today, it
comes into the list.

Only the fork is judged: our own scripts, our workflows, and the places where they meet files from
upstream. Upstream's files and our copies of them (`upstream` and `copy` in the map) are read where the
chain cannot be understood without them. Never suggest to change them for their own sake. If one of them
breaks our chain, suggest what we can do on our side.

## The chains

| Name | What it makes | First files |
| --- | --- | --- |
| `release` | the Russian release | `.github/workflows/ru_release.yml scripts/bash/make_ru_dpd.sh` |
| `decks` | Anki decks and CSVs for study-tools | `scripts/bash/update_decks.sh scripts/bash/move_class.sh scripts/bash/move_decks.sh scripts/bash/download_pali_classes.sh scripts/bash/pali_vocab_push.sh scripts/export` |
| `database` | daily work with the database | `scripts/cl_dps scripts/bash/rebuild_db.sh scripts/change_in_db scripts/work_with_csv db_tests` |
| `gui` | the DPS tab of gui2 | `gui2` |
| `web` | the Russian and SBS website | `exporter/webapp/main_ru.py scripts/bash/copy_dpd_to_server.sh scripts/server_dpdict/update-dpd-sbs.sh .github/workflows/ru_static.yml` |
| `translation` | Russian and Tamil texts | `kamma/translate/scripts scripts/ru_cognate` |
| `sync` | taking over the work of upstream | `kamma/upstream_sync/scripts .github/workflows/sync_upstream.yml tests/smoke_test_sync.py` |

The last part of `decks` lies in two sibling repos, which the map does not show. Give these files to a
helper, too: in `../sasanarakkha/study-tools/` `scripts/upload.sh`, `scripts/upload_asset.sh`,
`scripts/resume_upload.sh`, `tools/for_release.py` and `docs/`, and in `../dpd-pali-courses/` `docs/`.

## Who does what

| Who | What |
| --- | --- |
| You (Opus, effort max) | Choose the parts, give out the work, combine the reports, decide. Open only the lines that a finding stands on. |
| Sonnet, effort medium | Collects facts from one part of the chain. At most five at the same time. |
| Opus, effort medium | Answers one hard question about several files: do these two do the same, what breaks if one of them goes, where can the data get lost? At most two at the same time. |

- A helper knows nothing when it starts, and uses about 46,000 tokens before its first step. So give
  it a whole part of the chain, about 10 to 25 files. (In the chain `release`, each of three
  helpers used about 170,000 tokens and three minutes.) For a question that needs fewer than about five
  files, read them yourself.
- Set the model and the effort in the call, never start a copy of yourself (`fork`), and tell each
  helper not to start others. If your program has no helpers, do their part yourself.
- Nobody runs a script of the chain: many write, send or publish. Reading is allowed, and so is
  `sqlite3 "file:dpd.db?mode=ro&immutable=1" "select ..."`, as long as there is no file
  `dpd.db-wal`. If there is one, another program has the database open: leave out `&immutable=1`. Nobody opens `config.ini` or `.env`.

## The steps

1. **Map.** The first files are in the table above.

   ```bash
   uv run python kamma/improve/scripts/chain_map.py <first files>
   ```

   It shows each file with its owner, its length and who names it. It does not see what is put
   together while a script runs, templates, and files outside git. Read also the lines about this chain
   in `kamma/improve/ideas.md` (the file exists only while it holds ideas), `grep -F 'project <name> |' kamma/improve/log.md`, `kamma/roadmap.md` and the
   names in `kamma/drafts/`: what is known, planned or rejected there is not found again.
   `git status --short` shows what another session is changing now: name it, and do not judge it.
2. **Read the first files yourself**, to know the order of the steps. Then, before the helpers report,
   compare the finished result with its source: the newest release files, decks, CSVs or pages against
   the database. Every difference is a question for step 4.
3. **Collect the facts.** Cut the chain into two to five parts that belong together, and start one
   Sonnet helper for each, all at once. The order, with the gaps filled:

   > Work in <folder of the repo>, and only read. Do not run any of its scripts, do not open
   > `config.ini` or `.env`, and do not start other helpers. Here is one part of the chain
   > "<what it makes>": <the files with their owner, and the order of the steps>.
   > Read these files completely; upstream's only where you need them. Report facts, no suggestions,
   > each with `file:line`, in at most 80 lines:
   > 1. Steps: script | reads (files, tables) | writes (files, tables) | needs before it
   > 2. Written here, but not read in this part
   > 3. Read here, but not written in this part
   > 4. What happens if a file is missing or a step fails: does it stop, or go on, and who sees it?
   > 5. The same work in two places
   > 6. Settings (`config.ini` keys, arguments) that decide what is made
   > 7. What you could not find out
   > Write "none" where there is nothing. Guess nothing.

4. **Combine.** Put the tables together: what one part writes and no other reads, what one reads
   and nobody writes, what differs between two ways to the same result, what fails in silence.
   Every match is only a question until you have seen the lines.
   - What is made, what is released, and what the pages link to: compare these lists of names with a
     command, not by reading.
   - Every place that a helper reports as "goes on after an error" becomes a finding, or is named in
     step 8 as left out, with the reason.
5. **Hard questions.** Give those that need many files to an Opus helper, with the facts that you have
   and without your guess at the answer.
6. **Check each finding yourself.** Open its lines, and look for what would prove it wrong: another
   reader, a reason in a comment, in `git log -S"<text>" -- <files>` (without files it searches for minutes), in `registry.json`. If it can be measured in files that are
   there, or in a published release (first its file sizes, then one download outside the repo), measure it,
   and try the measuring on a file where the answer is known. What you cannot prove is left out, or marked "not proved".
7. **Save.** At most ten findings, the most useful first. Fewer are better, and none is a good result,
   too. Each becomes one line in `kamma/improve/ideas.md`, before the owner sees it, so that nothing
   gets lost:
   `- <date>, project <name>: <what is wrong or doubled, where>. Gain: <for the owner or the readers>. Effort: <small, medium or large>. Suggestion: <quick, thread, drop>`
   Lines that stood there before and belong to this chain go into the same list. And one line at the end
   of `kamma/improve/log.md`:
   `<date> | project <name> | checked | <n> findings, by <your model name> | -`
8. **Show the owner** a numbered list in plain English: what happens today, with an example, what it
   costs, what you suggest, and how sure you are. Below it: what was not looked at, which places that go on
   after an error you left out and why, how many helpers
   ran, and how many drafts a `yes` makes, normally one. Then ask, in one line, with the answers that
   the list allows: "`yes` to all suggestions · `1 3` · `drop 2, <reason>` · `later 4`". Wait.
9. **Record the answers.**
   - **approved, before the draft:** you know the files now, a later planner has to read them again. So
     settle every open point of the approved findings that can be checked without changing anything, and ask the
     owner the questions that only they can answer, all at once, each with your suggestion. Wait for the answers.
   - **approved:** as few drafts as reasonable, because a short list of threads gets done sooner: one file
     `kamma/drafts/<short-name>.md` for the chain, in parts that can be committed one by one. Only unrelated work, or
     work that would run for days, gets a draft of its own. A draft holds the need, the proof with its lines, the
     change, the owner's decisions, and what is still not checked, each with the reason (needs a live run, needs the
     owner's eyes); no tasks or phases, they are the planner's work. A small one is for `/kamma:quick`, a larger one for
     `/kamma:1-plan`. Its first lines name the model and effort for that step: Opus, medium, if causes and
     decisions are settled; Opus, high, if a design choice is still open. Add a row
     to the table below "At any time, they block nothing" in `kamma/roadmap.md`, with the path of the draft in
     the first column. Look at `git diff -- kamma/roadmap.md` before you edit it: another session may have
     lines there. Delete the line in `ideas.md`. Build nothing in this run.
   - **`drop`:** the line `<date> | project <name> | dropped | <the finding>: <reason> | -` in `log.md`. Delete the
     line in `ideas.md`.
   - **`later`:** the line stays in `ideas.md`.

   Check that `kamma/improve/lessons.md` has what went wrong with the skill itself ("Lessons about this
   skill" in `pipeline.md`). Then commit what you have changed, every file by name: `git add <files>`, and
   as a command of its own `git commit -m "pipeline: check the chain <name>" -- <files>`. Nothing is pushed.
   If `kamma/roadmap.md` has lines of another session, stage only your own (a patch with them, and
   `git apply --cached <patch>`), check that `git diff --cached --name-only` names only your files, and commit
   without `-- <files>`, which would take the other lines along.
10. **End** with the chains that have not been checked yet. For the next one, recommend a new session. The
    last line is: "The heavy part is done: type `/effort medium` now and keep the model, or open a new session."

## Scripts that belong to no chain

For the whole project, or when the owner asks: the same program with `--rest` and the
first files of all chains lists our scripts that none of them reaches. Copies and workflows are not in
this list.

```bash
uv run python kamma/improve/scripts/chain_map.py --rest <first files of all chains>
```

Many are started by hand, so the list is only a question. Show it with one suggestion for each script.
