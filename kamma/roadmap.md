# Open threads: what to run, in which order, with which skill

Made 2026-12-31, when 6 drafts and 3 leftover threads were merged into 5 threads. Update this file when a thread is
finished.

**To start a thread marked "Not approved":** read it, tell the agent it is approved, and the agent removes the marker from
`spec.md` and `plan.md`. Finish each thread with `/kamma:3-review`, then `/kamma:4-finalize`. One thread at a time.

| Order | Thread | What | Skill | Waits for |
| --- | --- | --- | --- | --- |
| 1 | `20261231_fork_cleanup` | Old archives, unused code, 11 broken test files, GitHub test run (#64, #63) | `/kamma:2-do` | approval |
| 2 | `20261223_auto_bold_examples` | Bold the headword in examples (upstream #249) | `/kamma:2-do` | nothing; `20261231_small_fixes` is finished |
| 3 | `20261223_epitaka-ru` | Russian DPD in ePitaka (#52) | `/kamma:2-do` | nothing; must come before 4 |
| 4 | `20261231_copy_less_upstream` | Fork files import upstream code instead of copying it (#65) | `/kamma:1-plan` for one group at a time, first 6.1 as a trial, then `/kamma:2-do` | 1 to 3 |

Finished: `kamma/archive/20261231_small_fixes/`, 2026-12-31. `upstream_text.md` there is a text the owner can post upstream.

**At any time, they block nothing:**

| Thread | What | Skill |
| --- | --- | --- |
| `20261229_db_audit`, separate part | Russian of the grammar TSVs | `/kamma:quick`, after you approve the suggestions |
| `20261228_sync_audit_fixes_leftovers`, command file, wrong target path, outdated pages | Small sync repairs, best before the next sync | `/kamma:2-do` for these three tasks |
| `20261116_ru-cognate` | Russian cognates (#10), already running | `/kamma:2-do`, start from its `handoff.md` |

**Waiting for something outside:**

| Thread | Waits for | Then |
| --- | --- | --- |
| `20261229_db_audit`, main part | Replies in upstream discussion 310 (none on 2026-12-31) | `/kamma:1-plan` to put the answers into the spec and plan the skill |
| `20261228_sync_audit_fixes_leftovers`, checks | The next upstream sync | `/update-upstream`, and note the checks in its retrospective |
| `20261228_sync_audit_fixes_leftovers`, shorter template | The five-sync review | decide there |
| `20261223_analyzer-examples` | A decision: it is a proposal (upstream #250) | `/kamma:1-plan` |

**Small steps outside a thread** (from `20261231_small_fixes`; delete a line when it is done):

- Next rebuild: `scripts/cl_dps/dpd-build-db`, answer "y" to the backup question. It deletes the 2,121 empty SBS rows. Then
  `uv run python scripts/change_in_db/delete_empty_sbs_rows.py --dry-run` must report 0, and #61 can be closed if nothing else
  in it is open.
- `/translate`, operation 1: 903 Russian words wait, 74 of them with an empty row. Not between 01:00-04:00 and 06:00-10:00 UTC
  on weekdays (full price).
- Owner posts `kamma/archive/20261231_small_fixes/upstream_text.md` upstream, if wanted (#67, #68).
- `scripts/work_with_csv/pat_for_anki.py` and its test hold uncommitted work of another session (`part_hyphens_to_dashes`).
  It belongs to `20261229_notation_conversion` in `../sasanarakkha/study-tools` and is committed with that thread.
- When upstream updates Flet to 1.1 or later, delete `gui2/flet_patch_dps.py` (`tests/gui2/test_flet_patch_dps.py` fails as a
  reminder). Not patched, because they start their own app: `gui2/ai_search_window.py` and two scripts in `gui2/utilities/`.

**New ideas:** ask an agent to add them to the thread that fits. Make a new draft only when none fits. A single approved
correction of a database entry needs no thread: use `/edit-db`.
