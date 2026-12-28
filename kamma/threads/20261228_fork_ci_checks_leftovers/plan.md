# Plan: leftovers of the fork CI checks thread

- [ ] 1. Check the `fork_checks.yml` run after the push. → verify: the run on `sbs-ru` is green.
- [ ] 2. Repair or remove the six failing test files. → verify: each passes by name, or is deleted with the user's approval.
- [ ] 3. Repair or remove the five test files that import missing code. → verify: each passes by name, or is deleted with the user's approval.
- [ ] 4. Check the next release run. → verify: the disk cleanup step is green.
- [ ] 5. Check Stage 1 in the next sync. → verify: Stage 1 continues, and the warning is empty after the sync.
