# Spec: Remove old files and unused code

- **Status:** draft, not approved. Nothing below is implemented.
- **Issue:** https://github.com/sasanarakkha/dpd-db-sbs/issues/64
- **Origin:** audit of the fork-local code (parent issue #66), 2026-12-25 at commit `0068412a3`.
- **Needs:** #60 (done). **Tier:** Fast.
- **Plan:** `plan.md` in this folder.
- **To start:** move this folder to `kamma/threads/` after approval.

**How sure each finding is**
- **[V]** read in the source or measured in the live database (read-only) by the main session.
- **[R]** reported by an audit agent and not read again. Check it before fixing.

No finding was reproduced against Anki or the live database. The failure cases come from reading the code.

## D. Cleanup

- **D1 [V]** `archive/dps`: 1,161 files, 90 MB. 1,126 are already in upstream's history; the other 35 are in the
  fork's own history. No live code uses it. *Owner decision 2.*
- **D2 [V]** `scripts/dps_archive`: 106 files. Used only by three tests of retired scripts. *Owner decision 2.*
- **D3 [V]** 49 of 144 attributes in `tools/paths_ru.py` and 45 of 103 in `tools/paths_dps.py` are used nowhere.
- **D4 [V]** Unused code: `exporter/webapp/static/tabs.js`, `sort_tests_by_name`, `load_tests_compat` and
  `show_failures_compat` in `dps_test_manager.py`, `headword_original` in `dps_view.py`. [R]: also `status.html` and
  `bold_definitions.html` in `sbs_templates` (keep the second if B12 uses it).
- **D5 [R]** Ten state files in `gui2/data` are both tracked and ignored.
- **D6 [V]** Local disk only: `dpd_operations.log` 174 MB, `temp/` 217 MB, 523 MB of garbage in `.git`.
- **D7 [V]** Two rules disagree. `kamma/workflow.md:139` says `kamma/archive/` is never committed; `guide.md:355` says
  to `git mv` threads there and force-add files (35 are tracked). `workflow.md:101` asks for updates in `docs/`,
  which AGENTS.md reserves for upstream.
- **D8 [R]** 14 pages in `docs_rus` are older than a later change to the English page. The largest: features, Dhamma
  Gift, Kindle, build_db, abbreviations.

**Russian TPR exporter: no action.** The audit first suggested retiring it. The registry already says to archive it
when upstream deletes `exporter/tpr/`, after the end of 2026. Follow that.

## Left over from #60

- `git_commit_dps()` is unused.

## Owner decisions

**Answered 2026-12-27:** the owner accepted the recommendation.

2. **Archives (D1, D2):** delete both after a git tag? Recommended: yes. First check that no other repo or server
   uses them.
