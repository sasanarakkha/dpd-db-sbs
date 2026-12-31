> **Not approved:** confirm with the user before you start.

# Plan: audit of the database by comparing related entries

Spec: `spec.md`. Discussion: https://github.com/digitalpalidictionary/dpd-db/discussions/310.

- [x] Look at the existing tests and find the gap.
- [x] Trial of routine 1 on verb forms, findings published.
- [x] Open the discussion and post the trial result.
- [ ] **Waiting:** read the replies in the discussion.
  → verify: each open question in `spec.md` has an answer or is marked "no answer".
- [ ] Update `spec.md` with the answers: drop or add routines, fix the way corrections are sent. Get the user's approval.
- [ ] Write the tasks for the skill and the first routine here. Not planned yet on purpose, because they depend on the answers.

## Separate part: Russian of the grammar TSVs

Does not wait for the discussion. Details: `russian_grammar_tsv.md`. The `translate` skill works on database columns, and its
guide does not mention these files, so it can serve only as a source of translation rules.

- [ ] Owner: approve or change the suggestions 2, 3 and 4.
- [ ] Draft the 12 missing `native` cells of `cond.tsv`. → verify: the owner has read them, and no cell is empty.
- [ ] Apply the approved suggestions. → verify: a search finds no old form in the files.
- [ ] Give the owner the rows of items 5 and 6 to read. → verify: each row has a decision.
