# Open threads: what to run, in which order, with which skill

Made 2026-12-31, when 6 drafts and 3 leftover threads were merged into 5 threads. Update this file when a thread is
finished.

**If the owner sends only this file:** do not start any work. Do the checks for "what is next" in `kamma/workflow.md` →
Project Rules (waiting threads, audit status). Then show at most three tasks that can start now, best first. For each one
give: why now, what a miss would cost, the model, and the exact prompt to paste into a new session. Below that, list in one
line each what waits for the owner's decision, and what may run at the same time.

**Which comes first:** a waiting thread that got its answer, then work that blocks a release or another task, then the next
step of `/pipeline-improvement`, then the rest, the lowest level first.

**Rule for this file:** every task, step and next action names its skill and model. Every task without a plan also gets
a level and what a miss would cost. Add these when you add or change an entry. The owner picks the effort; it is written
only where the level or a skill fixes it.

| Level | Method | When |
| --- | --- | --- |
| 1 | `/kamma:quick`, Sonnet | Small and clear, and a miss shows at once |
| 2 | `/kamma:quick`, Opus | Small, but needs judgement or a miss hides |
| 3 | `/kamma`, Sonnet | Several clear steps, easy to check |
| 4 | `/kamma`, Opus | Several steps with judgement, one sitting |
| 5 | `/kamma:1-plan`, Opus medium | Normal proper planning (the default) |
| 6 | `/kamma:1-plan`, Opus high or xhigh | Shared code or database writes, where a miss hides |
| 7 | `/kamma:1-plan`, Opus max | Extensive tasks |
| 8 | `/kamma:1-plan-egm`, effort as the owner chooses | A new design that is costly to undo |

**To start a thread marked "Not approved":** read it, tell the agent it is approved, and the agent removes the marker from
`spec.md` and `plan.md`. Finish each thread with `/kamma:3-review` (Opus), then `/kamma:4-finalize` (Sonnet). One thread
at a time.

Finished: `kamma/archive/20261231_improve_audit_first/` (the skill `/pipeline-improvement`), 2027-01-01.

Finished: `kamma/archive/20261231_copy_less_upstream/` (rest of #65: path files and Anki rows; the DPS GUI part was
dropped), 2026-12-31.

Finished: `kamma/archive/20261231_shared_help_exporter/` (part 6.3 of #65), 2026-12-31.

Finished: `kamma/archive/20261231_sbs_webapp_templates/` (part 6.1 of #65), 2026-12-31.

Finished: `kamma/archive/20261231_fork_cleanup/`, 2026-12-31.

Finished: `kamma/archive/20261231_small_fixes/`, 2026-12-31. `upstream_text.md` there is a text the owner can post upstream.

**At any time, they block nothing:**

| Thread | What | Skill |
| --- | --- | --- |
| `20261116_ru-cognate` | Russian cognates (#10). Waits for the owner's review of the 126 rows with words in `shared_data/ru_cognate/ledger.tsv` | after the review `/kamma:2-do` on Sonnet (phase 8, which writes to the database, on Opus); start from its `handoff.md` |
| draft `kamma/drafts/decks_chain_repairs.md` | One thread for the seven findings in the Anki deck chain, in four parts: missing words and examples, errors that nobody notices, vocabulary pages, each row built once. Parts 1 to 3 before the next deck release, part 4 before the rest of the audit | Level 6: `/kamma:1-plan`, on Opus high or xhigh. A miss puts missing or wrong cards into a release, unnoticed |
| draft `kamma/drafts/apple_dict_ru_download.md` | The Russian Apple Dictionary page offers a file that no release has. Waits for the owner's choice: change the page, or build and release the file | Change the page: level 1, `/kamma:quick`, on Sonnet. Build the file: level 5, `/kamma:1-plan`, on Opus medium. Until then the download link on the page does not work |
| no thread, never finished: `kamma/improve`, first | How our scripts work together. Five chains are not checked yet: database, gui, web, translation, sync. One chain in each session, see the order below | `/pipeline-improvement project`, on Opus, effort max |
| no thread, never finished: `kamma/improve`, then | Audit of our own scripts one by one, after the chains (except the first five, see the order below), so that no script is polished that is merged or deleted later. Five saved suggestions still need their test. What waits: `uv run python3 kamma/improve/scripts/audit_status.py` | `/pipeline-improvement audit 5`, on Opus, effort max; `/pipeline-improvement` shows all options |

**Order for `/pipeline-improvement`** (decided 2027-01-01: first a small real run of each part, then a check of the skill
itself, then the rest). Each step in a new session; delete a step when it is done, the numbers stay:

2. `/pipeline-improvement audit 5`, on Opus, effort max. It also finishes the saved suggestions that still need their test.
3. `/pipeline-improvement`, on Sonnet, effort medium: apply one or two approved suggestions.
4. Check of the skill itself, on Opus, effort max. Not with `improve`, which reads only the lessons, but with this prompt:

   > Review the skill `/pipeline-improvement`: all guides and programs in `kamma/improve/`. Judge them by what the real runs
   > produced: `log.md`, `ideas.md`, `lessons.md` if it exists, `suggestions/`, the new drafts and the commits. Which findings
   > were wrong, trivial or missed? Which steps cost much and brought little? Suggest only changes that have evidence from a
   > run. Change nothing before I approve.

5. A simple version of the skill for `dpd-pali-courses` and study-tools, after the fixes from step 4. Level 5: `/kamma:1-plan` on Opus
   medium (a miss is fairly contained), with `kamma/drafts/improve_skill_siblings.md`.
6. The other five chains, one in each session: database, gui, web, translation, sync, each with
   `/pipeline-improvement project`, on Opus, effort max. Then the rest of the audit
   (`/pipeline-improvement audit 5`, on Opus, effort max), but first part 4 of `kamma/drafts/decks_chain_repairs.md`, which
   rewrites `anki_csv.py` (`/kamma:2-do`, on Sonnet).

During steps 2 and 3, the owner tells the agent at once what is useless, unclear or too long, so that it is saved in
`kamma/improve/lessons.md`. After step 4, no more full
checks of the skill: the lessons and `/pipeline-improvement improve` are enough.

**Waiting for something outside** (when to check: `kamma/workflow.md` → Project Rules → Waiting threads):

| Thread | Waits for | Last checked | Then |
| --- | --- | --- | --- |
| `20261229_db_audit`, main part | Replies in upstream discussion 310 | 2027-01-01: none | Level 8: `/kamma:1-plan-egm`, to put the answers into the spec and plan the skill. A miss builds wrong judgements into a skill used on the database |
| `20261223_auto_bold_examples` | A reply in upstream issue #249 | 2027-01-01: none | `/kamma:2-do`: phases 1-3, 5, 6 on Sonnet; phases 4 and 7 on Opus |
| `20261223_analyzer-examples` | A reply in upstream issue #250 (it is a proposal) | 2027-01-01: none | Level 5: `/kamma:1-plan`, on Opus medium. A miss is fairly contained |

Work that waits for the next upstream sync is only in `kamma/upstream_sync/next_sync.md`; run it with `/update-upstream`,
on Opus.

**Small steps outside a thread** (delete a line when it is done):

- `/translate`, operation 1, on Sonnet: 903 Russian words wait, 74 of them with an empty row. Not between 01:00-04:00 and 06:00-10:00 UTC
  on weekdays (full price).
- When upstream updates Flet to 1.1 or later, delete `gui2/flet_patch_dps.py` (level 1: `/kamma:quick`, on
  Sonnet; a miss shows at once) (`tests/gui2/test_flet_patch_dps.py` fails as a
  reminder). Not patched, because they start their own app: `gui2/ai_search_window.py` and two scripts in `gui2/utilities/`.
- When `.git/roadmap_check.log` has about 10 lines (started 2027-01-01), or earlier if the upstream owner answers in
  https://github.com/bdhrs/kamma/issues/32 (on hold there since 2027-01-01, until our test is done): count how often a commit
  was stopped because a draft or thread was not updated here, and ask the owner whether the levels and sending only this file
  helped. Then update the text of the issue to what really worked, and prepare the PR for Kamma. Before the rule existed, one
  session forgot both of its rows. Level 5: `/kamma:1-plan`, on Opus medium. A miss suggests something to Kamma that does not
  work.

**New ideas:** ask an agent to add them to the thread that fits. Make a new draft only when none fits (`/kamma:draft`, on
Sonnet). A single approved correction of a database entry needs no thread: use `/edit-db`, on Sonnet.
