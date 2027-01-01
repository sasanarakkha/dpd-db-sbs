# Open threads: what to run, in which order, with which skill

Made 2026-12-31, when 6 drafts and 3 leftover threads were merged into 5 threads. Update this file when a thread is
finished.

**To start a thread marked "Not approved":** read it, tell the agent it is approved, and the agent removes the marker from
`spec.md` and `plan.md`. Finish each thread with `/kamma:3-review`, then `/kamma:4-finalize`. One thread at a time.

| Order | Thread | What | Skill | Waits for |
| --- | --- | --- | --- | --- |
| 1 | `20261223_epitaka-ru` | Russian DPD in ePitaka (#52) | `/kamma:2-do` | a decision: the owner doubts that it is needed (2026-12-31) |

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
| `20261229_db_audit`, separate part | Russian of the grammar TSVs | `/kamma:quick`, after you approve the suggestions |
| `20261228_sync_leftovers`, command file, wrong target path, outdated pages | Small sync repairs, best before the next sync | `/kamma:2-do` for these three tasks |
| draft `kamma/drafts/ru_deconstructor2_packing/` | Russian readers get only half of the word splits in GoldenDict. Before the next Russian release | `/kamma:quick` |
| `20261116_ru-cognate` | Russian cognates (#10), already running | `/kamma:2-do`, start from its `handoff.md` |
| no thread, never finished: `kamma/improve` | Audit of our own scripts. What waits: `uv run python3 kamma/improve/scripts/audit_status.py` | `/pipeline-improvement` shows the options and the models |

**Waiting for something outside** (when to check: `kamma/workflow.md` → Project Rules → Waiting threads):

| Thread | Waits for | Last checked | Then |
| --- | --- | --- | --- |
| `20261229_db_audit`, main part | Replies in upstream discussion 310 | 2027-01-01: none | `/kamma:1-plan` to put the answers into the spec and plan the skill |
| `20261228_sync_leftovers`, checks | The next upstream sync | the sync guide, Stage 1, reads this table | `/update-upstream`, and note the checks in its retrospective |
| `20261228_sync_leftovers`, shorter template | The five-sync review | the sync guide, Stage 4, suggests the review | decide there |
| `20261223_auto_bold_examples` | A reply in upstream issue #249 | 2027-01-01: none | `/kamma:2-do` |
| `20261223_analyzer-examples` | A decision: it is a proposal (upstream issue #250) | 2027-01-01: none | `/kamma:1-plan` |

**Small steps outside a thread** (delete a line when it is done):

- Next server update after `20261231_sbs_webapp_templates` (#65): SBS searches fail from the `git pull` until the restart at the
  end of `update-dpd-sbs.sh`. Check that the script reached "DONE", then search `dhamma` on the SBS page.
- SBS `home.html` (`/kamma:quick`): it is an older copy of upstream's page. Its Translations tab credits CST and SuttaCentral,
  upstream's credits OpenTipitaka and says that the English is made with Deepseek. Check the source on our server (the Russian
  page has the same credit), then use upstream's page if it fits; it needs `site_json_ld` in `main_ru.py`.
- Next rebuild: `scripts/cl_dps/dpd-build-db`, answer "y" to the backup question. It deletes the 2,121 empty SBS rows. Then
  `uv run python scripts/change_in_db/delete_empty_sbs_rows.py --dry-run` must report 0, and #61 can be closed if nothing else
  in it is open.
- `/translate`, operation 1: 903 Russian words wait, 74 of them with an empty row. Not between 01:00-04:00 and 06:00-10:00 UTC
  on weekdays (full price).
- Owner posts `kamma/archive/20261231_small_fixes/upstream_text.md` upstream, if wanted (#67, #68).
- At the next Russian release (`ru_release.yml`, `ru_release_kindle.yml`): check that the disk cleanup step is green (#63).
- When upstream updates Flet to 1.1 or later, delete `gui2/flet_patch_dps.py` (`tests/gui2/test_flet_patch_dps.py` fails as a
  reminder). Not patched, because they start their own app: `gui2/ai_search_window.py` and two scripts in `gui2/utilities/`.

**New ideas:** ask an agent to add them to the thread that fits. Make a new draft only when none fits. A single approved
correction of a database entry needs no thread: use `/edit-db`.
