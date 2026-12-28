# Spec: Run our tests on GitHub

- **Status:** draft, not approved. Nothing below is implemented.
- **Issue:** https://github.com/sasanarakkha/dpd-db-sbs/issues/63
- **Origin:** audit of the fork-local code (parent issue #66), 2026-12-25 at commit `0068412a3`.
- **Needs:** nothing; do it with `kamma/threads/20261225_sync_audit_fixes/`. **Tier:** Fast.
- **Plan:** `plan.md` in this folder.
- **To start:** move this folder to `kamma/threads/` after approval.

**How sure each finding is**
- **[V]** read in the source or measured in the live database (read-only) by the main session.
- **[R]** reported by an audit agent and not read again. Check it before fixing.

No finding was reproduced against Anki or the live database. The failure cases come from reading the code.

## Relation to other open work

- `kamma/threads/20261225_sync_audit_fixes/` is a separate audit of the sync workflow, made the same day. It
  owns the submodule check, the fetch flag, the dead "new templates" check, the database protection for
  `sync-pro` and the sync figures. They are not repeated here. Section C lists only what it does not cover.
- **The two audits disagree on one point.** That one says "do not redesign" the sync until five syncs are
  recorded. This one measured that real git merges would work (C4). Proposal: follow the other audit now and
  take the C4 figures to the five-sync review.

## C. Sync and CI

- **C1 [V]** Nothing warns before a local edit to an unregistered upstream file is overwritten. Overwriting is your
  rule (`decision_history.md`), so only a warning is missing, not protection.
- **C2 [R]** `validate_registry.py` accepts paths that do not exist, a misspelled category and a missing `sync_rule`.
  Dead entries today [V]: `exporter/goldendict/templates/sbs_example.html`, `scripts/other/`.
- **C3 [V]** No workflow runs tests or the registry validator. `typecheck.yml` runs on pushes to `main` and on pull
  requests, so never on a push to `sbs-ru`.
- **C4 [V]** Real git merges would work. The December sync (569 files) replayed as a normal merge gave 31 conflicts:
  21 in `kamma/` and `conductor/`, 4 submodules, 6 in code or settings. *Parked; see "Relation to other open work".*
- **C5 [V]** `anki_release.yml` cannot finish. It calls `scripts/work_with_csv/xlsx2csv.py`, deleted on 2026-11-11.
  Removing that step is not enough: `pat_for_anki.py` now reads a file from the study-tools repo, which the
  workflow does not check out. *Owner decision 3.*
- **C6 [V]** `jlumbroso/free-disk-space@main` is not pinned in `anki_release.yml`, `ru_release.yml` and `ru_release_kindle.yml`,
  which use `GH_PAT`.

## Owner decisions

**Answered 2026-12-27:** the owner accepted the recommendation.

3. **`anki_release.yml` (C5):** Done 2026-12-27: removed; see `kamma/drafts/5_20261227_release_and_rebuild_fixes/`. Was: repair or remove? You already build the decks on your computer with
   `update_decks.sh`. Recommended: remove. A repair needs a checkout of study-tools.
