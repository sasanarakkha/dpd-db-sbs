# Roadmap: what to do next

**Rule for this file** (from Kamma; add the project's own lines below)

- It holds the order of work, small steps outside a thread, and the levels. Waits stay in each thread's `spec.md`
  and each draft. Delete finished lines; keep no history.
- Never point into `kamma/archive/` for work: it is history only. Open work lives here, in a thread or in a draft.
- Whoever finishes a step, or adds, finishes or removes a thread or draft, updates this file in the same change.
- Each entry names its next command and model. A task without a plan also gets a level and what a miss would cost.
  The user can choose another.
- Order: a thread whose wait got its answer, then work that blocks a release or another task, then the lowest
  level first.
- Asked what is next, or sent only this file: start no work. Check each `Waits for` line and field. Show at most
  three tasks that can start now, best first, each with why now, what a miss would cost, the model and a prompt to
  paste. Then list what waits, what needs the user, and what can run in parallel.

| Level | Command and model | When |
| --- | --- | --- |
| 1 | `/kamma:quick`, fast (Sonnet) | Small and clear, and a miss shows at once |
| 2 | `/kamma:quick`, strong (Opus) | Small, but needs judgement or a miss hides |
| 3 | `/kamma`, fast | Several clear steps, easy to check |
| 4 | `/kamma`, strong | Several steps with judgement, one sitting |
| 5 | `/kamma:1-plan`, strong, medium effort | Normal planning (the default) |
| 6 | `/kamma:1-plan`, strong, high effort | Shared code or data writes, where a miss hides |
| 7 | `/kamma:1-plan`, strong, highest effort | Extensive work |
| 8 | `/kamma:1-plan-egm`, strong, effort as the user chooses | A new design that is costly to undo |

**This project:**

- Order: the next step of `/pipeline-improvement` comes after work that blocks something, and before the rest.
- Asked what is next, also run the audit status (`kamma/workflow.md` → Project Rules).
- The owner picks the effort; it is written only where the level or a skill fixes it.
- Finish each thread with `/kamma:3-review` (Opus), then `/kamma:4-finalize` (Sonnet). One thread at a time.

## Order

**Order for `/pipeline-improvement`** (decided 2027-01-01: first a small real run of each part, then a check of the skill
itself, then the rest). Each step in a new session; delete a step when it is done, the numbers stay:

5. A simple version of the skill for `dpd-pali-courses` and study-tools. Level 5: `/kamma:1-plan` on Opus
   medium (a miss is fairly contained), with `kamma/drafts/improve_skill_siblings.md`.
6. The other five chains, one in each session: database, gui, web, translation, sync, each with
   `/pipeline-improvement project`, on Opus, effort max. Then the rest of the audit
   (`/pipeline-improvement audit 5`, on Opus, effort max), but first part 4 of `kamma/drafts/decks_chain_repairs.md`, which
   rewrites `anki_csv.py` (`/kamma:2-do`, on Sonnet).

No more full checks of the skill: the lessons and `/pipeline-improvement improve` are enough.

**At any time, they block nothing:**

| Thread | What | Skill |
| --- | --- | --- |
| `20261116_ru-cognate` | Russian cognates (#10). | after the review `/kamma:2-do` on Sonnet (phase 8, which writes to the database, on Opus); start from its `handoff.md` |
| `20261229_db_audit`, main part | Audit of the database by comparing related entries | Level 8: `/kamma:1-plan-egm`, on Opus, to put the answers into the spec and plan the skill. A miss builds wrong judgements into a skill used on the database |
| `20261223_auto_bold_examples` | Auto-bold the headword when an example is chosen | `/kamma:2-do`: phases 1-3, 5, 6 on Sonnet; phases 4 and 7 on Opus |
| `20261223_analyzer-examples` | Find examples for missing words with the analyzer (a proposal) | Level 5: `/kamma:1-plan`, on Opus medium. A miss is fairly contained |
| draft `kamma/drafts/decks_chain_repairs.md` | One thread for the seven findings in the Anki deck chain, in four parts: missing words and examples, errors that nobody notices, vocabulary pages, each row built once. Parts 1 to 3 before the next deck release, part 4 before the rest of the audit | Level 6: `/kamma:1-plan`, on Opus high. A miss puts missing or wrong cards into a release, unnoticed |
| draft `kamma/drafts/release_sync_review_questions.md` | Five unchecked CodeRabbit questions about the release, SBS export and sync code | Level 2, `/kamma:quick`, on Opus. A miss could stop a release or a sync, or publish a wrong file |
| draft `kamma/drafts/upstream_small_faults.md` | Text about four small faults for upstream, not posted yet | owner only: post it or drop it |
| no thread, never finished: `kamma/improve`, first | How our scripts work together. Five chains are not checked yet: database, gui, web, translation, sync. One chain in each session, see the order above | `/pipeline-improvement project`, on Opus, effort max |
| no thread, never finished: `kamma/improve`, then | Audit of our own scripts one by one, after the chains (the first five are done), so that no script is polished that is merged or deleted later. What waits: `uv run python3 kamma/improve/scripts/audit_status.py` | `/pipeline-improvement audit 5`, on Opus, effort max; `/pipeline-improvement` shows all options |

Work that waits for the next upstream sync is only in `kamma/upstream_sync/next_sync.md`; run it with `/update-upstream`,
on Opus.

## Small steps

- `/translate`, operation 1, on Sonnet: 903 Russian words wait, 74 of them with an empty row. Not between 01:00-04:00 and 06:00-10:00 UTC
  on weekdays (full price).
- When upstream updates Flet to 1.1 or later, delete `gui2/flet_patch_dps.py` (level 1: `/kamma:quick`, on
  Sonnet; a miss shows at once) (`tests/gui2/test_flet_patch_dps.py` fails as a
  reminder). Not patched, because they start their own app: `gui2/ai_search_window.py` and two scripts in `gui2/utilities/`.

**Kamma trial** (since 2027-01-01): this repo tries a Kamma version that is not released yet. Asked what is next, also offer
the owner one line of this list that fits the work at hand, in one sentence. Never start one yourself, and never make up
work for it. Delete a line when it was tried, and tell the owner.

- Run `/kamma:4-finalize` without a thread name.
- Run `/kamma:handoff` without a thread name in a session about a thread that waits.
- Do a small step with a plain request, without a Kamma command.
- Save an idea with plain words: "write a draft for now: ...".
- Finalize a thread that leaves something to do later.
- Ask what is next after an answer came in #249, #250 or discussion 310.
- From about 2027-01-15, or when this list is empty: in the Kamma repo, run `/kamma:1-plan roadmap_upkeep_measurement`, on
  Opus medium (level 5). A miss suggests something to Kamma that does not work.

**New ideas:** ask an agent to add them to the thread that fits. Make a new draft only when none fits (`/kamma:draft`, on
Sonnet). A single approved correction of a database entry needs no thread: use `/edit-db`, on Sonnet.
