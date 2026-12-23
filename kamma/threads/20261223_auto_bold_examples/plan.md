# Plan: Auto-bold the headword when an example is chosen

GitHub issue: https://github.com/digitalpalidictionary/dpd-db/issues/249 (upstream #249)

Spec: `spec.md` in this folder. Read it first: it defines the numbered rules used below.

## Architecture decisions
- `bold_headword_in_example(text, lemma_clean, forms, word_forms)` goes in `exporter/analysis/example_bolding.py`, with no database session. `word_forms` is used only for idioms.
- Each rule is its own small function that returns text positions. One loop tries them in order and inserts the tags.
- Results must be the same on every run. Sort forms by length, then alphabetically, before trying them. The prototype sorts sets by length only, so ties vary between runs (21 or 22 entries worse than the first method).
- Collecting forms from the database is separate, beside it, and reuses `make_inflection_table(...)[1]`.
- `DpdExampleField` gets one method that collects forms and one that bolds and reports. `DpsExampleField` overrides only the first.

## Prototype
`prototype/` holds the measured read-only scripts. Port their logic, not their code style. They are saved as `.py.txt` so the pre-commit lint skips them. Run from the repo root: `uv run python -c "exec(open('kamma/threads/20261223_auto_bold_examples/prototype/bench6.py.txt').read())"`
- `bench3`: function `new` has single-word rules 1, 2, 3, 4 and 6; function `old` has the substring search used for rule 5
- `bench4`: `guess` picks a pattern when stem or pattern is blank
- `bench5`: `idiom` matches idiom words side by side (its `combo` is superseded by `final`)
- `bench6`: `apart` matches idiom words that are separated; `final` is the complete rule order and the reference for the scores

## Model Strategy
Fast = Sonnet, Pro = Opus. Pro phases only analyse, check and plan; Fast phases change code.

| Phase | Tier | Reason |
|---|---|---|
| 1. Protect the simple things | Fast | Clear tests, no design choices |
| 2. Single-word rules | Fast | Port the prototype, tests after each rule |
| 3. Idioms | Fast | Port the prototype, tests after each step |
| 4. Check the rules | Pro | Judge code and dictionary results before the GUI uses them |
| 5. GUI | Fast | Small wiring |
| 6. Real searches | Fast | Run and list results |
| 7. Judge the results | Pro | Decide which failures matter and specify fixes |

**Stop and ask for Pro** in any Fast phase if a simple case is lost, a score misses the "Done when" figures, or a rule seems to need a different design. Never adjust a rule or a saved test case only to make a test pass.

## Phase 1: Protect the simple things first — *Fast*
- [ ] Add tests for what the GUI does today: OK fills source, sutta and cleaned example in the right fields; the manual bold box works; the `<b>` button removes tags; DPS OK fills its fields
  → verify: `uv run pytest tests/gui2/test_dpd_fields_examples.py tests/gui2/test_dps_example_field.py -v` passes on the unchanged code
- [ ] Save about 300 real simple cases, spread over all parts of speech, in `tests/exporter/analysis/fixtures/bolding_simple.json` (text, lemma, forms, your bolding), and write `tests/exporter/analysis/test_bolding_simple.py`. The test needs no database
  → verify: it fails because the function does not exist yet
- [ ] Write rule 1 only
  → verify: `uv run pytest tests/exporter/analysis/test_bolding_simple.py -v` passes in full. From here this fixture is frozen: a failure means the code is wrong, and changing a case needs your approval
- [ ] Add general checks over the fixture: removing the tags gives back the exact original text; if rule 1 finds something, the full function returns the same result
  → verify: the same command passes

## Phase 2: Single-word rules, one at a time — *Fast*
- [ ] For each of rules 2 to 6: add its failing tests to `test_example_bolding.py`, including one case where it must not act, then write the rule
  → verify: after each rule, `uv run pytest tests/exporter/analysis/test_bolding_simple.py tests/exporter/analysis/test_example_bolding.py -v` passes in full
- [ ] Add the form collection with tests: filled pattern, `!` stem, guessed pattern, no similar word
  → verify: the same command passes
- [ ] Add a whole-dictionary check marked `slow`, skipped when `dpd.db` is absent. It reports simple cases lost, identical, different and unbolded
  → verify: `uv run pytest -m slow tests/exporter/analysis/test_bolding_dictionary.py -v` shows 0 simple cases lost; record the figures in `plan.md`

## Phase 3: Idioms — *Fast*
- [ ] Add failing tests: inflected verb, words apart, reversed order, word inside the idiom already inflected, one word missing gives no bolding, single-word lemma never reaches these rules. Then write the idiom rules
  → verify: the Phase 2 command passes in full, simple cases included
- [ ] Phase check: rerun the whole-dictionary check
  → verify: it meets "Done when", and results for single words are identical to Phase 2

## Phase 4: Check the rules — *Pro*
⚠️ MODEL SWITCH REQUIRED (Pro tier): judge the rules before the GUI depends on them
- [ ] Read the new code against `spec.md`, and read the entries the whole-dictionary check lists as different or unbolded. Change no code
  → verify: `plan.md` has a written verdict: either "rules accepted", or exact fix tasks added at the start of Phase 5, each with its own test

## Phase 5: GUI — *Fast*
⚠️ MODEL SWITCH REQUIRED (Fast tier): mechanical execution resumes
- [ ] Add failing tests, then wire Pass1/Pass2, then DPS: inflected form, `example_2`, blank pattern, blank lemma, not-found message, no DPS headword loaded
  → verify: the Phase 1 GUI command passes; the only Phase 1 expectation that changes is that the example now arrives bolded
- [ ] Update `exporter/analysis/README.md` and `kamma/upstream_sync/registry.json` (DPS entry, new test files in `unique_paths`)
  → verify: `uv run python3 kamma/upstream_sync/scripts/validate_registry.py` passes
- [ ] Phase check on each changed Python file: `ruff check --fix`, `ruff format`, `pyright` (`--project /dev/null` for `gui2/` and `tests/`), `pyrefly`
  → verify: no errors; `uv run pytest tests/scripts/change_in_db/test_fill_dhp_examples.py tests/exporter/analysis/test_fill_dhp_examples.py -v` passes

## Phase 6: Real searches — *Fast*
- [ ] Run about 50 real CST searches through search, clean and bold, read-only, across several books and parts of speech, idioms included
  → verify: list unbolded and wrong ones in `plan.md`, with the failure rate; if more than 10% fail, tell the user

## Phase 7: Judge the results — *Pro*
⚠️ MODEL SWITCH REQUIRED (Pro tier): decide which failures matter
- [ ] Sort the Phase 6 failures into: fix now, accept, or data problem. Change no code
  → verify: each failure has a decision in `plan.md`; any fixes are written as a new *Fast* phase with tests, ending with a rerun of the simple-case tests and the whole-dictionary check
- [ ] After any fixes, the user tries it in the app: a noun, a verb, a compound and an idiom in Pass2, a new word with no pattern, and one SBS example in DPS
  → verify: the user is satisfied; the upstream PR is then planned separately, without the DPS, registry and `kamma/` changes
