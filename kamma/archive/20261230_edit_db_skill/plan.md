# Plan: edit-db, a skill for approved edits of the DPD database

Spec: `spec.md`. Facts: `facts.md`. No GitHub issue. Plan approved by the owner on 2026-12-30.

## Architecture Decisions

- **Reuse the test managers of `gui2`**, copy no test logic. `DbTestManager().run_all_tests_on_headword(word)`;
  `DpsTestManager(None).run_all_tests_on_values(values)`.
- **Values for the DPS tests** come from `DpsFields.populate_dps_tab` (`gui2/dps_fields.py`), called with a small stand-in object
  that has `fields` and `_set_field_value`, so that joined fields such as `dps_grammar` are the same as in `gui2`. If that needs more
  than a small stand-in, write one mapping function in the script and test it against `populate_dps_tab`.
- **Test with a detached copy** of the row that holds the new values. The session object stays unchanged until the write.
- **Order of a headword write:** backup, change and `flush` in the session, save the corrections file, `commit`. File fails: roll
  back. Commit fails: put the old file content back.
- **Corrections file:** use `CorrectionsManager` (`gui2/corrections_manager.py`) with a stand-in toolkit that has `paths`; it saves
  safely and finds an existing entry. `update_corrections` stores every loaded column of the word it gets, so give it a word that
  holds only the columns of the form.
- **Own guide, not the shared `common.md`:** most of that file is about course texts, and it forbids writing headwords.
- **Entry point `.claude/commands/edit-db.md`:** `.gitignore` hides every folder named `skills`.

## Model Strategy

All phases run on Opus: the owner's decision of 2026-12-30, for safety.

| Phase | Tier | Suggested model | Reason |
| --- | --- | --- | --- |
| 1 Check | Pro | Opus | clear input and output, existing test managers |
| 2 Write | Pro | Opus | behaviour is fixed in the spec, each case has a test |
| 3 The skill | Pro | Opus | choosing and wording the rules |
| 4 First real use | Pro | Opus | writes to the real database |

## Phase 1 — Check an edit against the tests — *Pro*

- [x] 1.1 Create `scripts/change_in_db/apply_approved_edit.py` (first line: purpose; output through `tools/printer.py`) with
  `check <file>` for `headword`: read the JSON, compare the old values, refuse forbidden columns, run the tests on the present and on
  the new values, print differences, new failures and old failures with test name and column. Exit 1 on a new failure, a wrong old
  value or tests that cannot run.
  → verify: `uv run pytest tests/scripts/change_in_db/test_apply_approved_edit.py -v`, with cases for wrong old value, refused
  column, new failure, old failure (exit 0), broken test file. For 1389 `ajjhupekkhitar` a real `check` lists
  `meaning_lit: family root, no meaning_lit` as old.
- [x] 1.2 Add `russian` and `sbs` to `check`, with the DPS tests.
  → verify: a test compares the values for one word with a joined grammar (`verb` or `plus_case` filled) with what
  `populate_dps_tab` sets. Real `check` for 65126 `socati`: no failures.
- [x] 1.3 Add `kamma/edits/test_exceptions.tsv` with the line `commentary: add or -`, `all`, and the command `except`. DPS
  exceptions for one word go through `DpsTestManager.add_exception`. An unknown test name is refused.
  → verify: test cases: `all` silences the test, an id silences it only for that word, an unknown name exits 1. The tests work on
  copies; `git diff --stat db_tests/` shows no change by this work.
- [x] 1.4 Phase check: ruff check, ruff format, pyright, pyrefly on the script and its test (test file: pyright with
  `--project /dev/null`), then the test file.
  → verify: all pass.

## Phase 2 — Write an approved edit — *Pro*

- [x] 2.1 `write <file>` for `russian`: `check`, refuse if `gui2/main.py` runs, dry run without `--apply`, backup of the full row as
  JSON to `kamma/edits/backups/`, write, read back. No `russian` row yet: create it and say so in the output.
  → verify: test cases for dry run (database unchanged), `gui2` running (process check replaced), backup content, only the approved
  column changed. By hand: with `gui2` open, a dry run names it.
- [x] 2.2 `write <file>` for `headword`: as 2.1, plus the corrections file.
  → verify: test cases for a new entry (same columns as the entry `deva_11764`), a waiting entry extended and `_changed` joined, other
  entries unchanged, failed file save (database unchanged), failed commit (file unchanged).
- [x] 2.3 Prove that the entry suits its readers: on a temporary database, `_apply_correction` of
  `scripts/change_in_db/apply_all_corrections.py` with the new entry changes nothing, because the values are there already.
  → verify: a test case for it.
- [x] 2.4 Describe the script in `scripts/change_in_db/README.md`. Add the test to `.github/workflows/fork_checks.yml` if it needs no
  database, `config.ini` or submodule.
  → verify: the test passes with `dpd.db` not opened (path set to a temporary file).
- [x] 2.5 Phase check as 1.4, plus `tests/gui2/test_corrections_manager.py` and
  `tests/scripts/change_in_db/test_apply_all_corrections.py`.
  → verify: all pass.

## Phase 3 — The skill — *Pro*

- [x] 3.1 Add to the DPS block of `.gitignore`, without a slash at the end of the two links: `kamma/edits/feedback.tsv`,
  `kamma/edits/scripts`, `kamma/edits/handoff.md`, `kamma/edits/history/`, `kamma/edits/backups/`. Then make the two links
  (`facts.md`, section 4).
  → verify: `git status --short` shows none of them; from dpd-db, `feedback.py list dpd --count`, `sbs_sync.py show 41723 --group dhp`
  and `dpd_lookup.py socati` run.
- [x] 3.2 Create `kamma/audit/decisions.md` (columns `Date | Place | Decision | Why / source`) with the sections `Many entries`,
  `Headwords`, `Russian`, `SBS`, and an empty `kamma/edits/improvements.md`. Record there the owner's decision on
  `commentary: add or -`.
  → verify: `decisions.py find commentary` finds it, `decisions.py check` exits 0, and a wrong row makes it exit 1 (then remove it). If
  the script needs class sections, name the sections so that it works; do not change the shared script.
- [x] 3.3 Write `kamma/edits/guide.md`: start, find, test, propose, write, finish; tests and exceptions; where each kind of correction
  goes (`facts.md`, section 3); feedback rows and marks; record of decisions; handoff and history; what is only reported; reminders for
  the owner. Take over the rules of `common.md` that fit: one approval per edit, stop when something goes beyond it, what counts as a
  decision, no sender names. The SBS part names the order: `check`, consistency tests, backup, `sbs_sync.py --apply`, consistency
  tests, restore if it failed.
  → verify: every command in the guide is run once as written (writing ones as a dry run); each numbered point of "What it should do"
  and each point under "Tests" in `spec.md` has its place in the guide.
- [x] 3.4 Create `.claude/commands/edit-db.md` on the model of `translate.md`. Add to `AGENTS.md` where the skill is and that it also
  holds inside a kamma thread. Add to `kamma/workflow.md` → Project Rules the rule for threads that change database content: plan and
  do read the guide and the decisions; a decisions file inside a thread is only a worksheet; review checks against them; finalize moves
  new rules and decisions to the skill. Model: "Threads that change course material" in `../dpd-pali-courses/kamma/workflow.md`.
  → verify: `git check-ignore .claude/commands/edit-db.md` prints nothing; every path in the new text exists.
- [x] 3.5 In `../dpd-pali-courses/kamma/edits/common.md` (linked into study-tools): replace "Until dpd-db has its own edit skill, the
  owner enters it in `gui2`" with the skill's name, and say that "Never write DPD headwords" holds for those two repos. First look at
  `git status` there; if the file is already changed, tell the owner before touching it. It needs its own commit there.
  → verify: the old sentence is found in neither repo.
- [x] 3.6 Registry: compare `local_changes` and `watch_for` of `.gitignore` in `kamma/upstream_sync/registry.json` with the new lines
  and correct them. `scripts/change_in_db/` and `kamma/` are covered already.
  → verify: `uv run python3 kamma/upstream_sync/scripts/validate_registry.py` passes.

## Phase 4 — First real use — *Pro*

These steps write to the real database, so each waits for the owner's approval of the proposal, as in every use of the skill.

- [x] 4.1 A Russian row from the feedback, proposed: `socati` (65126), add `страдает`.
  → verify: the value is in `dpd.db`, the backup exists, the row is marked `yes`.
- [x] 4.2 A headword row with an old failure, proposed: `ajjhupekkhitar` (1389), "who looks on with equanimity".
  → verify: the warning about `meaning_lit` came with a suggestion; the value is in `dpd.db` and in `corrections_deva.json`;
  `deva_11764` is unchanged; the row is marked `yes`.
- [x] 4.3 SBS: `check` and a dry run of `sbs_sync.py` on a real `dhp` row, with the consistency tests.
  → verify: the tests pass and the row is unchanged.
- [x] 4.4 The owner opens both words in `gui2` and sees the new values.
  → verify: the owner's answer. Tested (user, 2026-12-30): "gui test are good"
- [x] 4.5 Prompt for OpenBot, given to the owner in the chat (R10): one week before each full moon it checks the corrections and additions
  and sends them with `scripts/cl_dps/dpd-upstream-push-corrections`. The owner sets up the task; nothing is built in this repo.
  → verify: the read-only commands of the prompt were run on 2026-12-30; the push itself was not.

## Leftovers

- `√muc 2`, feedback row `note-2026-12-29T12:34:30`. **Done:** the matrix of `√muc` in `dpd.db` has 149 bold words; row marked `yes`.
- Audit of the `sbs` and `russian` tables. **Saved:** already in `kamma/threads/20261229_db_audit/spec.md`.
- An edit of a new headword that waits in `additions_deva.json`. **Done:** the script refuses it, with a test.
- `add_exception` in `gui2/dps_test_manager.py` reached only the first of two tests with the same name. **Done:** reaches all, with a test.
- `backup_dps.py` reminder in `../dpd-pali-courses/kamma/edits/common.md`. **Done:** sentence corrected there.
- Old sentence about `gui2` in an archived thread of dpd-pali-courses. **Dropped:** it is history.
- `sqlite3 -readonly dpd.db` sometimes cannot open the database. **Dropped:** the guide uses plain `sqlite3 dpd.db`.
- Review findings (`review.md`). **Done:** all fixed.
- Reminder task in OpenBot (R10). **Dropped here:** the owner sets it up outside the repo.
- A real SBS write has not been tried. **Dropped:** no row needs one now; the guide has the backup and the way back.
