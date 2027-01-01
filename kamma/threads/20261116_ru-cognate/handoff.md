# Handoff — 20261116_ru-cognate (issue #10)

## UPDATE 2027-01-01 (LATEST, supersedes every older block below) — phase 8 done, next is phase 9
- Review done in the ledger with the user's rule: **only cognates with a similar meaning, and a likeness
  a reader sees without any etymology** (spec 10; the second half came after the write, so 44 units were cleared again). Details in plan 7.1. The
  choices are the agent's own judgement, not checked in Vasmer or Derksen.
- Written to `dpd.db` with `scripts/ru_cognate/ru_cognate_write.py --apply`: 9,031 headwords of 146 units, then 44 and later 2 more units
  cleared (√bhar, palāpa) and 3 changed, 100 stay; undo list in
  `shared_data/ru_cognate/undo.tsv`; backup refreshed. 82 headwords of these units have no `russian` row: re-run the writer once they do.
- Nothing committed.
- Next: phase 9 (`--add-new` and Op 7; the translate-skill-overhaul folder is gone, so the 9.0 precondition looks
  met), then phase 10 (README, registry, gates).

## UPDATE 2026-11-18 (superseded) — waiting for the user's ledger review (plan 7.1)

### State
- Phases 1–6 done (6.1zf, 6.2, 6.3, 6.4 all `[x]`). Phase 7.1 is the open STOP: the user reviews
  `shared_data/ru_cognate/ledger.tsv` and continues in a NEW session after finishing.
- Everything is committed and on `origin/sbs-ru` (latest `d1e71ca97`). Only `misc/pat-bi/` is untracked and is NOT
  this thread's — report it, never stage it. Issue #10 (sasanarakkha/dpd-db-sbs) has a status comment
  (issuecomment-6962594510) with the review instructions and the `pending` label.
- Ledger (1,607 rows): verified 126, disputed 529, none 951, pending 1 (`parā`: model gave prefix `пере-`, rejected
  by word validation twice; left alone — ask the user: mark `none` or ignore), proposed 0.
- Column order (last three): `ru_flagged` (reference), `ru_final`, `decision`.
- Review sentinel (spec 10 amended 2026-11-18): `ru_final` = `non` (or empty) means "no Russian word";
  `NO_VALUE` and `final_words(row)` in `scripts/ru_cognate/ru_cognate_ledger.py` are the single definition. The ledger
  is pre-filled: all 655 verified/disputed rows have `decision = y` (user changes `y` → `n` to reject); the 529 rows
  without a kept word have `ru_final = non`; the 126 rows with words are the real review work. A no-word row is never
  written whatever `decision` says (`y` on it = warning only). A row with words is written only with `decision = y`.
  Any `ru_final` that is neither the sentinel/empty nor all-Cyrillic words is an error.
- Post-AI quality (baseline.md → 6.3, 6.4): 126 rows kept words, 153 rows flagged words (110 flag-only), no loans in
  `ru_final`. Gold 10/13 in `ru_final` (cha → шестой only, add `шесть` by hand; nāma `имя` and aṭṭha `восемь` only
  flagged, code sound `weak`). Sheet pairs: 7 kept, 3 flagged only.
- No DB writes have happened; `dpd.db` untouched.

### What the user does (before the next session)
Look at the 126 rows with words: change `decision` `y` → `n` where rejecting; edit `ru_final` where a word is wrong;
move an accepted `ru_flagged` word into `ru_final` (flagged words are never written unless moved). Real words must be
Cyrillic. Zed note: `remove_trailing_whitespace_on_save` is already false in the user's settings, yet the last row once
lost its trailing tabs (cause unknown) — in the next session first check every ledger line has 18 tab-separated fields.

### Next session (`/kamma:2-do 20261116_ru-cognate`)
1. 7.1 verify (report problems, do not fix silently): every line has 18 fields; every verified/disputed row has
   `decision` `y` or `n`; `ru_final` is `non`/empty or all-Cyrillic words (check with `final_words`); list any `y` on a
   no-word row as a warning. Mark 7.1 `[x]`. Add a small review-check helper only if the plan/spec asks for it.
2. Phase 8: 8.1 tests first, then `scripts/ru_cognate/ru_cognate_write.py` per spec 11 (in-memory SQLite) using
   `final_words`; 8.2 gates; 8.3 read `db/backup_tsv/backup_dps.py`, state side effects, run it, dry-run the writer,
   **STOP for the user's go-ahead**; 8.4 `--apply`, backup again, verify counts (the 3 existing `дверь` rows unchanged).
3. Phase 9 needs thread `20261116_translate-skill-overhaul` finalized first (task 9.0 precondition). Phase 10:
   README, registry `unique_paths` (new paths are not registered yet), `validate_registry.py`, final gates, draft commit
   message in plan 10.2.

### Standing rules
Recommendation inline, never ask to switch models; targeted test file paths only (never a bare full-suite run);
agent runs no git unless asked, and checks `git diff --cached` first (a pre-staged `misc/pat-bi` once rode along in a
commit and had to be amended out); no `tools/` edits (`git diff --stat tools/` empty); off-peak only for any AI call
(no `--allow-peak`); gates on every touched file (ruff check --fix, ruff format, pyright — `--project /dev/null` for
tests — pyrefly `--min-severity warn`); `tests/scripts/ru_cognate/` has 4 files, 166 tests pass.

### Files in this thread
`scripts/ru_cognate/{ru_cognate_etyma,ru_cognate_ledger,ru_cognate_sound,ru_cognate_ai}.py`, 4 test files + 4 fixtures in
`tests/scripts/ru_cognate/`, `shared_data/ru_cognate/{ledger.tsv,sheet_snapshot.csv}`, thread files. `temp/` clean.

### Failed attempts / notes
Strict pass combination (keep needs keep in both passes) loses some true cognates: √thu 1 стоять/стать/ставить,
ahaṃ я, iti и/он/их (code sound `none`), √gas горло/жерло — visible in `verifier_note`; user chose to leave them for
review. An optional looser rule (flag instead of drop when etymon is `same` in both passes) is recomputable offline
from the notes.

(Older updates below.)

## UPDATE 2026-11-17 (latest, after 6.2 propose)
6.2 `propose` ran: 40 batches, 996 rows changed. Ledger: pending 1, none 951, proposed 505, verified 37, disputed 113.
The 1 leftover is `parā` (model gave prefix `пере-`, rejected by `parse_words` twice) — decide: leave `pending`, set
`none` by hand, or ignore. Next: 6.3 `verify --no-thinking --passes 2 --batch-size 5` on the 505 `proposed` rows
(~100 batches × 2 requests × ~16 s ≈ 55 min, off-peak only; resume by re-running). Uncommitted: ai.py, its test,
ledger.tsv, thread files. `temp/ru_cognate_run` deleted.

(Older updates below.)

## UPDATE 2026-11-17 (latest) — validation run done (6.1zd, 6.1ze); 6.1zf waiting for the user's decision
`--units-file` added to `ru_cognate_ai.py` (7 new tests, 160 pass across the 4 test files; ruff, pyright, pyrefly clean).
Ran `verify --no-thinking --passes 2 --batch-size 5 --units-file` off-peak on 100 fresh units (50 roots + 50
families, incl. all 13 gold; seed 20261117; key list in `baseline.md` → `### 6.1zd–6.1zf`). 21 batches, 42 requests
(4.4 / 16.1 / 27.2 s min / median / max); no `finish_reason=length`, no exit 2. Only the 100 listed rows changed.
Ledger: proposed 413, pending 997, none 47, verified 36, disputed 113. No DB writes. Nothing committed.

**Results**
- Gold (13): all as spec amendment g expected. Kept дверь, бдеть/бодрый/будить, знать, брат, новый, три, бровь,
  мать, вдова, два, шестой (cha; no шесть candidate = known join gap). Flagged only (code sound `weak`):
  имя (nāma), восемь (aṭṭha). Also flagged: двор, знамя.
- Roots (50): verified 17 / disputed 33; kept words 23 (17 rows); flagged words 21; 4 flag-only rows
  (√ghaṭ 1, √bhaj 2, √han, √mih 1); 14 rows with `pass 2 differs`.
- Families (50): verified 15 / disputed 35; kept words 15 (15 rows); flagged words 15; 6 flag-only rows
  (nāma, aṭṭha, hima, miñja, loha, loṇa); 13 rows with `pass 2 differs`.
- Near misses (etymon same + form base, dropped): mostly meaning far/drifted or sound weak. Likely real cognates
  lost: √thu 1 стоять/стать/ставить (pass disagreement), ahaṃ я and iti и/он/их (code sound `none`),
  √gas горло/жерло (meaning drifted).
- Recommendation given (confidence 7/10): proceed to 6.2/6.3 unchanged; strict rule held on all gold. Optional
  rule change (flag instead of drop when etymon `same` in both passes) is recomputable offline from
  `verifier_note`; sound `none` cases would need a threshold change in `ru_cognate_sound.py`. Leaning: leave
  for phase 7 review.

**Next decision (user):** proceed to 6.2 (`propose` for 997 pending, off-peak) then 6.3 (`verify --no-thinking
--passes 2 --batch-size 5`; the 100 validation rows are already done), or change the rule first. 6.1zf is `[~]`.
`temp/ru_cognate_check` deleted.

**Uncommitted, ready to commit:** `scripts/ru_cognate/ru_cognate_ai.py`, `tests/scripts/ru_cognate/test_ru_cognate_ai.py`,
`shared_data/ru_cognate/ledger.tsv`, thread files (plan/baseline/handoff).

## State (2026-11-17) — 6.1za–6.1zc DONE, waiting for the user's "continue"
- Strict pass combination implemented (spec 7 amendment f): keep needs keep in both passes, drop if either drops, else flag.
- 50 pilot rows recomputed offline. Ledger: proposed 513, pending 997, none 47, verified 5, disputed 45. No DB writes. Nothing committed.
- Kept: √akkh око; √agg огонь; √ad еда; √is искать; √kās 2 кашель. Flagged: √ad яд; √ādā дар; √i 1 идти; √ikkh око; √ud вода.
- Uncommitted, ready to commit: `scripts/ru_cognate/ru_cognate_ai.py`, `ru_cognate_ledger.py`, `ru_cognate_sound.py`,
  the 4 test files, `shared_data/ru_cognate/ledger.tsv`, thread files (153 tests pass, gates clean).
- Next: 6.2 `propose` for 997 pending (off-peak, no `--allow-peak`), then 6.3
  `verify --no-thinking --passes 2 --batch-size 5`.
- Standing rules: recommendation inline; never ask to switch models; targeted test paths only; agent runs no git; no `tools/` edits.

## Resume
`/kamma:2-do 20261116_ru-cognate` after "continue".

## Results of 6.1za–6.1zc (details in baseline.md → 6.1za–6.1zc)
- Rule: per word, keep only if both passes keep; drop if either drops; else flag. Code in `apply_verify_pair`; 153 tests pass (4 ru_cognate test files); ruff, pyright, pyrefly clean; `git diff --stat tools/` empty.
- 50 pilot rows recomputed offline from their notes (no AI calls; pass-1 outcomes round-trip asserted). Only `status`, `verifier_verdict`, `ru_final`, `ru_flagged` changed.
- Counts: proposed 513, pending 997, none 47, verified 5, disputed 45.
- Kept (5 rows): √akkh око; √agg огонь; √ad еда; √is искать; √kās 2 кашель.
- Flagged (5 rows, user decides at phase 7): √ad яд; √ādā дар; √i 1 идти; √ikkh око; √ud вода.
- Lost vs run G: учить (√uc) and квас (√kaṭh 2) flagged in run G, now dropped (passes disagreed); all other run G flagged words not listed above are dropped too.
- `temp/ru_cognate_pilot` deleted. 6.1zc is `[~]` until the user says "continue".
