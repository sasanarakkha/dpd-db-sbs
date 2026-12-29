> **Thread type:** Loop (standing thread)

# Plan: Grammar TSV fixes (protocol)

## Architecture Decisions
- Find-and-replace only, never hand edits. The dry-run list guards against false positives; the diff check proves nothing extra changed.
- One explicit user request per cycle, so approvals and diffs stay small and reversible.
- The replace tool is a throwaway script in `temp/`, deleted after the cycle; pattern and scope are kept in the cycle record.
- Baseline captured once in `baseline.md`; cycles compare against it and do no other preliminary work.

## Per-Cycle Protocol
1. **Report:** Take the correction the user explicitly asked for. Do not search for other issues.
2. **Analyze:** Exact pattern, file/column scope, dry-run match list with context, false-positive risks.
3. **Approval (HARD STOP):** Wait for explicit approval of the match list before any edit.
4. **Implement:** Apply the approved matches only.
5. **Validate:** Per spec Validation Standards.
6. **Record:** Write `cycles/NNNN_slug.md` (pattern, scope, match count, validation results).
7. **Handoff:** Update `handoff.md`.
8. **Learn:** Curate `learnings.md`.

## Read Contract
A cycle reads only `spec.md`, `plan.md`, `handoff.md`, `learnings.md` (and `baseline.md` for validation numbers). Cycle records are read only on demand.

## Pre-Commit Cross-Check (final step, before the commit)
When the user says all corrections are done and the thread is ready for the final commit, do NOT go straight to commit. First remind the user:
> "Before committing: switch to a different model in a NEW session and have it double-check all uncommitted changes for anything overlooked."

Brief to give the reviewing model (read-only; no edits without approval):
- Scope: `git diff` of `shared_data/pali_class/grammar/*.tsv` (all cycles 0001-0004+; skip `samasa.tsv` unless this thread touched it), plus `cycles/*.md` and `learnings.md` for the conventions applied.
- Check for: remaining sg/pl, case, person and gender mismatches between `gramma` / `eng` / `native`; part-count mismatches; inconsistent conventions (вещь/предмет, ты/вы, case prepositions); typos, Latin letters in Russian text, stray whitespace; meaning errors against `dpd.db`; accidental changes outside approved cells (row/column counts vs `baseline.md`).
- Output: a findings list with file:line, current value, proposed fix, confidence. The user decides; approved items go into the next cycle here.
After the cross-check findings are resolved (or declined), draft the commit message(s) and hand off to the user to commit.

## Closed (2026-12-28)
The owner declared the loop complete. Corrections of grammar cards now go through the `edit-all` skill of `../dpd-pali-courses`. Cycles 0001-0005 were committed on 2026-11-09 (`c2d0ef52f`); the "uncommitted" state in `handoff.md` is outdated.

## Leftovers
Rules of `learnings.md`: saved in `../dpd-pali-courses/kamma/threads/20261228_course_feedback/spec.md` ("Rules for the grammar TSVs"). Open items, all saved in the `plan.md` of that thread, under Leftovers:
- `cond.tsv`: 12 rows without Russian (`translate` skill).
- `anta_prp`: singular and plural mixed in the Russian; `е` and `ё` mixed: choices of style for the owner.
- `a_pp` 3707 and 37375, `a_masc` 342, 343, 39943, `as_masc` 51512: Russian chosen by an agent, for a person to look at.
- `a_adj` 3833 `ранее (вещи)`: noticed, not decided.
- Cycle 0005 (8 cells) had no second reader; the cells were checked to be in place on 2026-12-28.
- Abbreviation `in comps`, "compoun": in the list of the main project. The golden test passes again.
- Dropped: `samasa.tsv` of unknown origin, since committed with later work.
