# Plan: leftovers from the sync audit fixes

Spec: `spec.md`. Not approved.

- [ ] Move `update-upstream.md` to `kamma/upstream_sync/`, symlink it from `~/.claude/commands/`, add it to the README table.
  → verify: `/update-upstream` appears in a new session.
- [ ] At the five-sync review, decide whether to shorten the sync thread `plan.md` template; `plan.md` must still exist
  for the spec-gate hook, and `tests/test_upstream_sync_docs_policy.py` reads the template.
  → verify: `uv run pytest tests/test_upstream_sync_docs_policy.py -v` passes.
- [ ] In `build_mapped_action()` add `"target_exists": false` for a missing derived file, after checking that
  `sync_schema.py` accepts it; mention it in guide § Stage 2 step 1.
  → verify: a new test in `tests/test_prep_analyzer.py` for a renamed shadow passes.
- [ ] In the next sync, watch the fetch, the `sync-pro` database probes and the two pin-check runs.
  → verify: each is noted in that sync's retrospective.
