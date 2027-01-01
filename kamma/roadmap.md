# Open threads: what to run, in which order, with which skill

Made 2026-12-31, when 6 drafts and 3 leftover threads were merged into 5 threads. Update this file when a thread is
finished.

**To start a thread marked "Not approved":** read it, tell the agent it is approved, and the agent removes the marker from
`spec.md` and `plan.md`. Finish each thread with `/kamma:3-review`, then `/kamma:4-finalize`. One thread at a time.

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
| `20261228_sync_leftovers`, command file, wrong target path, outdated pages | Small sync repairs, best before the next sync | `/kamma:2-do` for these three tasks |
| `20261116_ru-cognate` | Russian cognates (#10). Waits for the owner's review of the 126 rows with words in `shared_data/ru_cognate/ledger.tsv` | after the review `/kamma:2-do`, start from its `handoff.md` |
| draft `kamma/drafts/decks_chain_repairs.md` | One thread for the seven findings in the Anki deck chain, in four parts: missing words and examples, errors that nobody notices, vocabulary pages, each row built once. Parts 1 to 3 before the next deck release, part 4 before the rest of the audit | `/kamma:1-plan` |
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

5. A simple version of the skill for `dpd-pali-courses` and study-tools, after the fixes from step 4: `/kamma:1-plan` with
   `kamma/drafts/improve_skill_siblings.md`.
6. The other five chains, one in each session: database, gui, web, translation, sync. Then the rest of the audit,
   but first part 4 of `kamma/drafts/decks_chain_repairs.md`, which rewrites `anki_csv.py`.

During steps 2 and 3, the owner tells the agent at once what is useless, unclear or too long, so that it is saved in
`kamma/improve/lessons.md`. After step 4, no more full
checks of the skill: the lessons and `/pipeline-improvement improve` are enough.

**Waiting for something outside** (when to check: `kamma/workflow.md` → Project Rules → Waiting threads):

| Thread | Waits for | Last checked | Then |
| --- | --- | --- | --- |
| `20261229_db_audit`, main part | Replies in upstream discussion 310 | 2027-01-01: none | `/kamma:1-plan` to put the answers into the spec and plan the skill |
| `20261228_sync_leftovers`, checks | The next upstream sync | the sync guide, Stage 1, reads this table | `/update-upstream`, and note the checks in its retrospective |
| Russian release (`ru_release.yml`) | The next upstream sync | 2027-01-01 | check that the disk cleanup step is green (#63), and that `ru-dpd-goldendict.zip` holds `ru-dpd-deconstructor2`; that the three DPD + locale export steps are green, and `dpd+rus-goldendict.zip` shows Russian meanings |
| Database rebuild | The next upstream sync | 2027-01-01 | `scripts/cl_dps/dpd-build-db`, answer "y" to the backup question (deletes the 2,121 empty SBS rows); then `uv run python scripts/change_in_db/delete_empty_sbs_rows.py --dry-run` must report 0, and #61 can be closed if nothing else in it is open |
| Server update (#65) | The next upstream sync | 2027-01-01 | SBS searches fail from the `git pull` until the restart at the end of `update-dpd-sbs.sh`; check that the script reached "DONE", then search `dhamma` on the SBS page |
| `20261228_sync_leftovers`, shorter template | The five-sync review | the sync guide, Stage 4, suggests the review | decide there |
| `20261223_auto_bold_examples` | A reply in upstream issue #249 | 2027-01-01: none | `/kamma:2-do` |
| `20261223_analyzer-examples` | A reply in upstream issue #250 (it is a proposal) | 2027-01-01: none | `/kamma:1-plan` |

**Small steps outside a thread** (delete a line when it is done):

- `/translate`, operation 1: 903 Russian words wait, 74 of them with an empty row. Not between 01:00-04:00 and 06:00-10:00 UTC
  on weekdays (full price).
- When upstream updates Flet to 1.1 or later, delete `gui2/flet_patch_dps.py` (`tests/gui2/test_flet_patch_dps.py` fails as a
  reminder). Not patched, because they start their own app: `gui2/ai_search_window.py` and two scripts in `gui2/utilities/`.

**New ideas:** ask an agent to add them to the thread that fits. Make a new draft only when none fits. A single approved
correction of a database entry needs no thread: use `/edit-db`.
