# Plan: Wrong results in the webapp, GoldenDict and Anki

Spec: `spec.md` in this folder. Codes such as B10 refer to it. Status: draft, not approved.

## Working rules

- Find anchors by the quoted text, not by line number. Line numbers are from 2026-12-25.
- Items marked [R] in the spec: confirm in the code first. If the finding is wrong, write that down and skip it.
- Failing test first, then the fix. Run only the named test files, never the full suite.
- Never test on the live `dpd.db`, the real Anki collection or the real TSV files. Use `tmp_path` or a copy.
- Every touched Python file passes `ruff check --fix`, `ruff format`, `pyright` and `pyrefly`. For files under `gui2/`
  and `tests/` use `uv run pyright --project /dev/null <file>`.
- Any new, renamed or removed fork file: update `registry.json` in the same change, then run
  `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`.
- Do not touch `resources/`, `gui2/data/*.json` or other open threads.

## Tasks

- [ ] **3.1 (B10)** `preloads_ru.py`: use `or_(Lookup.epd != "", Lookup.rpd != "")`. Correct the registry text, which
  describes something else. Test: a Russian-only and an English-only key are both found.
- [ ] **3.2 (B11)** Remove `"link"` from `convert_newlines()`. Test with word 9115: several links, no `<br>` inside one.
- [ ] **3.3 (B12)** Add `/sbs/bd_search`, sharing one function with `/bd_search`, and call it from `app.js` on SBS pages.
  It uses `sbs_templates/bold_definitions.html`.
- [ ] **3.4 (B14)** Copy upstream's `list_open` logic for thanks and bibliography into both help exporters. Test: the last
  row of the file is in the output. E5 replaces this later.
- [ ] **3.5 (B13, B15, B16, B17)** Confirm each, then fix each with its own test.
- [ ] **3.6 (B18)** Check chapter 2 for example 2 in `db/models.py`.
  → verify: the named tests, then open `/`, `/sbs` and the bold search of both, and build both GoldenDicts once.

## Before finishing

- [ ] Ruff, format, pyright and pyrefly on the touched files; the named tests; the registry validator.
- [ ] `git status --short` shows only files of this task.
- [ ] Prepare the commit message and stop. The owner commits.
