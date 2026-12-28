> **Not approved:** confirm with the user before you start.

# Leftovers of the fork CI checks thread

From `kamma/archive/20261228_fork_ci_checks/`, issue https://github.com/sasanarakkha/dpd-db-sbs/issues/63.

1. **Workflow not run on GitHub.** `.github/workflows/fork_checks.yml` passed only in a clean local clone. High
   confidence that it is still unchecked. Check the run after the owner's push.
2. **Six fork test files fail**, also in the normal checkout: `test_move_decks`, `test_common_roots_anki_test_field`,
   `test_common_roots_export`, `test_dps_logic`, `test_readme_standards`, `test_ask`. Seen on 2026-12-28; causes not
   examined. They are not in the workflow.
3. **Five fork test files import code that does not exist:** `test_check_readmes`, `test_generate_draft`,
   `test_list_dirs`, `test_model_eval`, `test_tpr_exporter_ru`. Seen on 2026-12-28. They are not in the workflow.
4. **Pinned disk cleanup action not run** in `ru_release.yml` and `ru_release_kindle.yml`. It is the version `@main`
   gave on 2026-12-28, so the risk is low. Check at the next release.
5. **Overwrite warning after the next sync.** The Stage 1 step listed 15 `gui2` files. The list should be empty after
   the next sync, and Stage 1 as a whole has not run with the new step.
