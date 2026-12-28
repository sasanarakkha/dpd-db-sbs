# Plan: Upstream sync, small fixes from the December audit

Spec: `spec.md` in this folder. Status: implemented and reviewed 2026-12-28, not committed; next is `/kamma:4-finalize`.

**Issue:** https://github.com/sasanarakkha/dpd-db-sbs/issues/51 (stays open)

**Tier:** Pro for all phases. The work is small, so there is no model split.

## Working rules
- Find anchors by the quoted text, not by line number. Line numbers are from 2026-12-25.
- Failing test first, then the fix. Run only the named test files, never the full suite.
- Every touched Python file passes `ruff check --fix`, `ruff format`, `pyright` and `pyrefly`. For files under
  `tests/` use `uv run pyright --project /dev/null <file>`.
- Use `pr` for output, `Path` for paths, modern type hints, and a one-sentence docstring at the top.
- Do not touch `resources/other-dictionaries`, `gui2/data/*.json` or other open threads.

## Phase 1: Submodule pins

- [x] **1.1 Tests first:** create `tests/test_check_submodule_pins.py`. Replace the GitHub lookup with a fake; no
  network in the suite. Each test must fail for its own reason:
  - a pin that GitHub does not have → reported, exit 1
  - an upstream submodule path with no pointer in our index → reported, exit 1
  - a lookup that fails for another reason (offline, 404) → reported as "could not check", exit 1
  - a pin that lags behind upstream but exists → passes, because lag is allowed
  → verify: all fail before the script exists.
- [x] **1.2 Script:** create `kamma/upstream_sync/scripts/check_submodule_pins.py [thread_dir]`.
  - Our pins: `git ls-files -s -z`, mode `160000`. Read the index, not `HEAD`, so it works before the Sync commit.
  - Upstream paths: `git ls-tree -r -z <sha>`, using the manifest's `to_upstream_sha` when `thread_dir` is given,
    otherwise the SHA in `accepted_sync.json`.
  - URLs: `git config -f .gitmodules --get-regexp '\.(path|url)$'`.
  - Lookup: `gh api repos/<owner>/<repo>/commits/<sha>`. Success = exists; HTTP 422 = missing; anything else, or a
    URL outside GitHub, = could not check. Run the lookups in parallel with a `ThreadPoolExecutor`.
  - It only reports. It never changes a pointer.
  → verify: `uv run pytest tests/test_check_submodule_pins.py -v` passes.
- [x] **1.3 Known-bad input:** by hand, look up `0af3762a3c8f684314181e4cbee3fc94fc89e9f4` in
  `digitalpalidictionary/other-dictionaries`, then run the script on the real repo.
  → verify: the first is "missing"; the second passes on all pins.
- [x] **1.4 Guide, § Stage 3 step 2 (Verify):** add the script. If a pin is missing, stop and ask the user which
  commit to use; do not copy upstream's pin without checking it too.
- [x] **1.5 Guide, § Stage 3 gotchas:** shorten "Every `.gitmodules` path needs a gitlink in `HEAD`" to one
  sentence pointing to the script. Keep the `git update-index --add --cacheinfo` repair command.
- [x] **1.6 Guide, § Stage 3 step 4:** the guide now says to stage the sync's files by name (since 2026-12-28), never
  `git add .`. After that sentence, add this command as a last check; it takes out a moved pointer staged by mistake:

  ```
  git diff --cached --raw --diff-filter=M | awk '$1==":160000"{print $NF}' | xargs -r git restore --staged --
  ```

  It leaves added and removed submodules staged, which is wanted. Tested in a throwaway repo on 2026-12-25.
- [x] **1.7** Add the script to `templates/sync_thread_plan.md` item 3.2.
  → verify: `uv run pytest tests/test_upstream_sync_docs_policy.py tests/test_init_sync_thread.py -v` passes.

## Phase 2: `execute_sync.py`

- [x] **2.1 Fetch, test first:** in `tests/test_execute_sync.py` change the expected call
  `["git", "fetch", "upstream"]` to `["git", "fetch", "--no-recurse-submodules", "upstream"]`.
  → verify: the test fails, then passes once `execute_sync()` uses the same list.
- [x] **2.2 Dead check, test first:** in `test_run_sync_assertions_uses_python_git_checks` remove the third mocked
  result and the third expected call. Then delete the block in `run_sync_assertions()` from `new_files = [` to
  `pr.yes("no new templates")`. Keep the diff summary and the `db/models.py` check.
  → verify: `uv run pytest tests/test_execute_sync.py tests/test_sync_deletion_propagation.py -v` passes, and
  `rg "new templates|new_templates" kamma/upstream_sync/scripts` finds nothing.

## Phase 3: Database protection for `sync-pro`

- [x] **3.1 Test:** create `tests/test_db_read_only_role.py` with temporary SQLite files:
  - with `DPD_GUI2_ROLE=contributor-server`, a write through `get_db_session` raises `OperationalError`
  - without it, the same write succeeds, which proves the test can fail
  - use a separate file for each case, because `db_helpers.py` caches one engine per path
  → verify: both pass; no test opens `dpd.db`.
- [x] **3.2 Agent file:** in `.claude/agents/sync-pro.md` replace the "Probe on a copy of `dpd.db`…" bullet in
  Analyse mode with this bullet under "## Limits", so it covers every mode:

  > - Never write to the live `dpd.db` unless an approved plan item says so. Start every probe with
  >   `DPD_GUI2_ROLE=contributor-server`, which makes `get_db_session` read-only. If the code opens the
  >   database itself (`sqlite3.connect`, `create_engine`) or must write, use a copy
  >   (`cp -c dpd.db temp/<area>_probe.db`) and delete it afterwards. Names mislead:
  >   `generate_root_matrix()` commits.

  → verify: `uv run pytest tests/test_upstream_sync_docs_policy.py -v` passes.

## Phase 4: Sync figures

- [x] **4.1** Replace the table in `kamma/upstream_sync/templates/retrospective.md` with these rows:
  - Upstream commits / files changed (`git`)
  - Sessions (main / close / docs), and why any were extra (`handoff.md`)
  - Commits (`git log`)
  - `sync-pro` / `sync-fast` dispatches; any that could not be resumed (`handoff.md`)
  - Questions asked (`handoff.md`)
  - `DECIDED` items the user objected to
  - Problems found in manual testing
  - Problems found since the previous sync closed: fixes in `git log`, failed release runs

  Dropped: `DECIDED` / `RESOLVED` counts, questions the user found unnecessary, token use.
- [x] **4.2 Guide, § Handoff:** in "Running counts", say that the count is updated at every gate and that a new Close
  session adds one to the session count. Extra closing sessions were the figure lost in December.
- [x] **4.3** Update the "Next review" sentence in `archive_improvements.md` §31 to name the same figures.
  → verify: `rg "unnecessary questions|Token use" kamma/upstream_sync` finds nothing.

## Phase 5: Record and final checks

- [x] **5.1** Add §32 to `archive_improvements.md`: a workaround for a failing command must not close the note
  until its cause is checked. December silenced the submodule fetch error, and the release failed the same day.
- [x] **5.2** Run ruff, pyright and pyrefly on the touched Python files.
  → verify: clean, or each remaining warning is listed with its reason.
- [x] **5.3** Run `validate_registry.py` and the sync tooling tests: `test_check_submodule_pins`,
  `test_db_read_only_role`, `test_execute_sync`, `test_sync_deletion_propagation`, `test_stage1`,
  `test_sync_status`, `test_init_sync_thread`, `test_upstream_sync_docs_policy`.
  → verify: all pass. `kamma/` is in `no_sync_files`, so the new script should need no registry entry.
- [x] **5.4 Registry descriptions.** Compare `local_changes` and `watch_for` in
  `kamma/upstream_sync/registry.json` with the new code and correct them, for each changed file that has a
  description there. On 2026-12-28 no file of this plan has one, so this
  applies only if the work touches another file.
  Then run `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`. A pass is not enough: the
  validator does not notice an outdated description. Repeat this step after every later change to these files, also
  one the owner asks for while testing.
- [x] **5.5** Run `git status --short` and confirm that only files of this plan changed.
- [x] **5.6** Prepare the commit message and stop. The title must not start with `#sync: upstream `, because the
  shadow check would take it for a sync commit. Suggested:

  ```
  fix(sync): check submodule pins and guard the live db

  Refs sasanarakkha/dpd-db-sbs#51
  ```

## Optional: items that can wait

O.3 is part of this thread (2026-12-28): do it before Phase 5. The others wait for the five-sync review; do them only if
the owner asks. None depends on another.

- [ ] **O.1 Command file in git:** move the file to `kamma/upstream_sync/update-upstream.md` and put a symlink in
  `~/.claude/commands/`, as `git-make-branch.md` already does. Add it to the README table.
  → verify: `/update-upstream` still appears in a new session.
- [ ] **O.2 Shorter thread `plan.md`:** reduce the template to a pointer to the guide. Several tests in
  `tests/test_upstream_sync_docs_policy.py` read this template and must change too. `plan.md` must still
  exist, because the spec-gate hook needs it. Recommended: leave it until the five-sync review.
- [x] **O.3 Stage 3 stop text:** in `sync_status.py` change "All items in dynamic_plan.md marked [x]" to
  "All items in area_plans/ marked [x]".
  → verify: `uv run pytest tests/test_sync_status.py -v` passes.
- [ ] **O.4 Wrong target path:** in `prep_analyzer.py` `build_mapped_action()`, when the derived file does not exist,
  add `"target_exists": false`. Check first that `sync_schema.py` accepts the extra field, and mention it in
  guide § Stage 2 step 1.
  → verify: new test in `tests/test_prep_analyzer.py` for a renamed shadow.

## Resolved: `resources/other-dictionaries`

Nothing to do; see the spec.

## Verification record (2026-12-28)

- Baseline before the work: 108 sync tooling tests passed, registry valid. After: 115 passed, registry valid; ruff,
  pyright and pyrefly clean on the six touched Python files. The full suite was not run (owner's job).
- 1.3: `0af3762a…` → missing (HTTP 422). All 11 current pins pass, with and without a thread directory.
- 1.6: the command was run again in a throwaway repo: it unstaged the moved pointer and left the added and removed ones.
- 5.4: no changed file has a description in `registry.json`.

## Changes made in review (2026-12-28)

These replace the text of the tasks above; see `review.md`.
- 1.2: the script also reports a `.gitmodules` path without a pointer when upstream does not have it either.
- 1.6: the command also unstages a new pin the user approved, so the guide says to stage that one afterwards and to run
  the checker again on the final index.
- 3.2: the copy is made with `sqlite3 -readonly … ".backup …"` instead of `cp -c`, which misses rows still in the WAL.

## Leftovers

Placed at finalize, 2026-12-28. New thread: `kamma/threads/20261228_sync_audit_fixes_leftovers/`.

- O.1, O.2, O.4: saved in the new thread.
- `execute_sync.py` in a real pull, `sync-pro` following the database rule, and the new guide steps: saved in the new
  thread, to be checked in the next sync.
- Pin checker with a real thread folder: done at finalize (`kamma/archive/20261222_upstream_sync`, 11 ok).
- Review finding 5 (a wrong thread folder ends in a traceback): dropped, the message already names the path.
- Full test suite: dropped from this thread, it is the owner's job.
