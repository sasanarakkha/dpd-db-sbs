> **Not approved:** waiting for answers. Do not build anything before the owner of DPD has replied in the discussion and the user has approved this spec.

> **Waits for:** main part only: replies in https://github.com/digitalpalidictionary/dpd-db/discussions/310 (last checked: 2027-01-01)

# Spec: audit of the database by comparing related entries

- **Discussion:** https://github.com/digitalpalidictionary/dpd-db/discussions/310 (upstream, Ideas, opened 2026-12-29). No GitHub issue yet.
- **Trial findings:** `shared_data/db_audit_trial/verb_forms_findings.md` (48 entries, linked from the discussion)
- **Model for the method:** the course audit, `../dpd-pali-courses/kamma/audit/audit-guide.md`. Its scripts and units are made for Markdown files, so only the method carries over.

## Idea

`db_tests/` has about 550 column rules, nearly all about one row at a time, and about 30 relationship checks. This audit covers what they do not: it compares related entries with each other and judges meaning. It must not repeat the existing tests.

Planned form: a skill `audit-db` in this repo.

1. Scripts find candidates, skipping exceptions that are already accepted.
2. Claude judges them in small batches against the example of the entry.
3. The user gets a findings file per batch: ID, lemma, field, current value, suggestion, reason, confidence.
4. Decisions are recorded, so refused points do not come back. A pattern that keeps coming back becomes a rule in `db_tests/`.
5. The audit never writes to the database.

## Routines

Counts are raw candidates from quick queries on 2026-12-29, not confirmed errors.

| # | Routine | What it checks | Trial result |
| --- | --- | --- | --- |
| 1 | Parent and child | Root family of a verb form against the verb in `derived_from` | tried, see below |
| 2 | Same word, numbered entries | Same lemma, pos and construction: does the analysis match? | 551 differ in `sanskrit`, 132 in `derived_from`, 102 in `compound_type` |
| 3 | Links and families | Synonyms and antonyms both ways; family names exist as headwords | 611 antonym targets and 393 compound family names without headword; 7,083 synonyms not returned |
| 4 | Examples | Same passage has the same text and source everywhere; later, compare with the CST text | 949 with differing text, 325 with differing source |
| 5 | Root family reading | One root with all its families: meanings, wrong family, missing members | needs judgement, not tried |
| 6 | Compound, word, idiom and set families | The same reading for the other families | needs judgement, not tried |
| 7 | Gaps by frequency | Common words without `meaning_1` | 914 with `ebt_count` of 20 or more |

Transitivity, inside one entry: do `trans`, `plus_case` and the example agree? 30 candidates, some clearly fine (`+inf`). Between entries: does the verb lack an entry for a use that its participle has?

Dropped: root sign of a verb against `dpd_roots.root_sign`. It gave 705 candidates, and the samples were mostly normal causatives.

## Result of the trial (routine 1)

Script: `prototype/verb_forms_check.py`. Of 48 candidates: 11 wrong `derived_from`, 14 where the verb exists only under another root, 8 with one root written in two ways, 8 with different prefixes, 4 unclear, 2 interpretation, 1 false alarm. Judged from the database fields only, not from commentaries or grammar books.

Known faults of the check:

- It looks only at present verbs as parents. That caused the false alarm: `dassaṃ` comes from `dassati 1.1`, a future.
- It leaves out unfinished entries (no `meaning_1`), compounds, and verbs that have an unfinished numbered entry.

## Decided by the user

- Fixes are meant for upstream, not only for this fork.
- **Figurative meanings:** many meanings are figurative in context. Check each case against its example. Flag it only when it is clearly wrong there; leave a matter of interpretation as it is.
- **Transitivity follows the context.** One verb can take different objects in different contexts, and these become separate entries. A form that differs from its verb in `trans` is not an error by itself.

## To add later (user, 2026-12-30)

- The audit must also cover the `sbs` and `russian` tables. The Russian part may be partly connected with the checks of the `translate` skill (`kamma/translate/pipeline.md`). How is not worked out yet.
- The edit skill comes first: `kamma/archive/20261230_edit_db_skill/` (done). Approved audit fixes can then be applied through it.

## Open, asked in the discussion

1. Does the owner have something like this already, or plans for it?
2. Must synonyms always point both ways? If not, that check is dropped.
3. Should a verb with several cases in one entry be split, e.g. `viramati` (`+acc or +dat or +abl`)? 48 finished present verbs have this.
4. How does the owner want the fixes: the GUI corrections file or a list? The way through `gui2/data/corrections_deva.json` is not checked yet.
5. Which part of the database needs this most?
6. Should a second verb be added when it exists only under another root, e.g. `pamajjati` (`√majj`)?
7. Are `√badh` / `√bandh`, `√lag` / `√lagg` and `√vaddh` / `√vaḍḍh` separate on purpose?
8. Is `pari √ap` in `pariyatta` against `pari ā √ap` in `pariyāpuṇāti` on purpose?

## Separate part: Russian of the grammar TSVs

`russian_grammar_tsv.md` in this folder (added 2026-12-31 from a draft). It is about TSV files, not the database, and does
not wait for the discussion. It needs its own approval.
