# Project Rules (from original upstream)

Apply these in addition to your baseline global instructions `~/.claude/CLAUDE.md`.

## Project Overview

Digital Pali Dictionary.

## Python Type Hints
- Please add type hints to all code, especially when it is missing in existing code.
- Use modern type hints not old type hints
  - Use `dict[str, str]` not `Dict[str, str]`
  - Use `tuple[str, str]` not `Tuple[str, str]`
  - Use `list[str]` not `List[str]`
  - Use `| None` not Optional[None]

## Use Path from Pathlib
- Use Path for anything related to filepaths, not os.

## Flet
- When answering questions about Flet refer to the /resources/flet-docs folder.
- gui2 runs **Flet 1.0.1**. Closing a dialog with `dialog.open = False` leaves the instance on `page._dialogs`; a later `page.show_dialog` of the same instance raises "Dialog is already opened" — guard reopen paths. Escape on modal dialogs is handled once, globally, by `cancel_top_dialog` in `gui2/ui_utils.py`; new popups only need a "Cancel" or "Close" button.
- gui2 must stay usable at half-screen width (838 px). An `expand` control cannot sit in a `wrap=True` row, so give it a fixed width there. To render at that width: run the app with `FLET_FORCE_WEB_SERVER=true` and `page.web = False`, then screenshot through Chrome's debugging protocol (a size override lasts only for the connection that set it, so send mouse events on the same one).
- Flet 1.0 `page.run_task` accepts only an `async def` function; a lambda that returns a coroutine raises `TypeError`, and a page whose session has left raises `AttributeError`. Test fakes of `run_task` must raise the same `TypeError`.

## Context7
Use Context7 MCP (`mcp__plugin_context7_context7__resolve-library-id` + `query-docs`) for up-to-date docs on project libraries:
- `SQLAlchemy` — ORM, sessions, queries, relationships
- `Flet` — GUI widgets and layout
- `FastAPI` — webapp routes and middleware (`exporter/webapp/`)
- `aksharamukha` — transliteration script names and options
- `requests` — HTTP client usage

## GitHub (upstream repository)
- Unless otherwise specified the repository in question is https://github.com/digitalpalidictionary/dpd-db.
- **Solve:** Read the specified GitHub issue using `get_issue` and offer solutions. Show code snippets of suggested changes.

## DPD Database Model (`db/models.py`)
Key models include `DpdHeadword` (main entries), `DpdRoot`, `Lookup`, and `Family*` groupings. 
**`DpdHeadword` relationships:** `.rt` → `DpdRoot`, `.fr` → `FamilyRoot`, `.fw` → `FamilyWord`, `.it` → `InflectionTemplates`, `.su` → `SuttaInfo`
For full table & column documentation, you MUST read `docs/technical/dpd_headwords_table.md`.
**JSON pack/unpack:** Many string columns store JSON. Access via `foo_pack(list)` / `foo_unpack` property.

---

## Tools/printer.py
Use `from tools.printer import printer as pr` for colored terminal output and timing. See `tools/printer.py` for the full API. If initialized with a log file path, operations log to TSV.
- Use `pr` for all script output: `pr.green_tmr("task")` → `pr.yes("ok")` on success (`green_tmr` prints the task and starts the timer, so "ok" and the timing stay on the same line; plain `pr.green` adds a newline and never starts the timer), `pr.no(f"{n} files")` + `pr.amber(f)` per item on failure. Collect per-item warnings during the step and print them after `pr.yes`/`pr.no`, never between `green_tmr` and the result. No bare `print()`. Shell scripts have no `echo` step labels. (Same rule in `../dpd-pali-courses/AGENTS.md` → Output & Debugging and `../sasanarakkha/study-tools/AGENTS.md` → Python Coding Standards; change all three.)
- Use `icecream` (`from icecream import ic`) for debug output, not `print()`.

## Bash Scripts
- **Never use `echo` for terminal output in bash scripts.** All terminal output must go through `tools/ask.py`.
  Available colors: `red`, `green`, `yellow`, `blue`, `magenta`, `cyan` (default), `white`.
  - **Statements / info messages** — print with color, no pause:
    ```bash
    uv run tools/ask.py --print "Starting backup..."
    uv run tools/ask.py --print --color green "Done."
    uv run tools/ask.py -p -c red "Error: file not found."
    ```
  - **Interactive prompts** — print with color, wait for single keypress, `q` aborts:
    ```bash
    answer=$(uv run tools/ask.py "Proceed? [y/n] ")
    answer=$(uv run tools/ask.py --color yellow "Overwrite existing file? [y/n] ")
    if [ "$answer" = "y" ]; then ...
    ```

## Data Verification
- For questions about actual dictionary data (which source codes exist, how a field is populated, row counts), query the live `dpd.db` directly (`sqlite3 dpd.db` or `get_db_session`). The `db/backup_tsv/` files are regenerated backups overwritten on each db backup — not the live source of truth. Don't infer data shape from TSVs or downstream exporter code.

## Dependencies

### Optional/transitive deps belong to their parent — don't list them as bare standalones
- If a package is only needed because another package loads it (an engine, backend, or feature plugin), prefer declaring it through the parent's extra rather than as its own top-level entry — the dep then self-documents and auto-removes if the parent is ever dropped.
- Why it matters: these are dynamic, string-keyed imports (`pd.read_excel` → `import_optional_dependency("openpyxl")`). No static tool (deptry, grep, pipdeptree) can see them, so a bare entry looks unused and gets wrongly pruned — only a test/build run reveals the break.
- EXCEPTION — keep it bare WITH an inline comment naming the owner when the extra is unusable:
  - the extra is too broad (e.g. `pandas[excel]` pulls 5 engines we never use, so we keep bare `openpyxl` for `pd.read_excel`), or
  - no extra provides it (e.g. `httpx2` is starlette's TestClient backend, but no fastapi/starlette extra ships it — their extras pull the old `httpx`).
  - In both cases the comment is mandatory so the dep never again looks orphaned.
- Before removing any dep that looks unused, confirm it is not a parent's optional engine/backend, then re-run the full test suite AND a build cycle — `uv sync` succeeding proves nothing about dynamic imports.

## Testing
- Slow tests (those that parse large CST XML) are marked `@pytest.mark.slow` and are deselected by default (`addopts = -m 'not slow'`). Run them on demand with `uv run pytest -m slow`. New tests that parse big source files should be marked `slow`.

## Pre-commit gate
- **TOUCH A FILE = OWN ITS LINT.** The moment you edit any file, you are responsible for making it pass `ruff check` AND `pyright` cleanly — including PRE-EXISTING errors you did not introduce. The hook stages the whole file and rejects the commit on any error in it, so "it was already broken" is not an out. Fix every reported error with a real, behaviour-preserving fix (never `# noqa`). This is a repeated issue — do not skip it.
- The hook runs ruff + pyright on EVERY staged Python file (top-level `exclude:` in `.pre-commit-config.yaml` only covers `archive/`, `scripts/archive/`, `scripts/bash/`, `tools/writemdict/`). So editing any other file — even a one-line import swap — stages it and subjects its PRE-EXISTING lint errors to the gate, which blocks the commit. Before finishing, run `uv run ruff check <file>` + `uv run pyright <file>` on every touched file and fix ALL reported errors with real, behaviour-preserving fixes (narrow blind `except Exception`, direct boolean returns, `next(iter(d))`, etc.) — not `# noqa`. `gui2/` is pyright-excluded but NOT ruff-excluded, so it commonly carries pre-existing ruff violations that only surface when you touch the file.

## Performance Work
- Never `INSERT OR REPLACE` on `lookup` (blanks the other 16 columns); use `ON CONFLICT ... DO UPDATE SET <col> = excluded.<col>` (see the `_raw_sql_sync` pattern in `tools/lookup_sync.py`).
## Repo Gotchas
- `.gitignore` ignores ALL `__init__.py` files, so a package `__init__.py` re-export can never be committed. Import new symbols from their concrete module.
- `dpd.db` runs in WAL mode: writes land in `dpd.db-wal` and the main file's mtime does not move. Never use the timestamp to decide whether the database changed — read the data.
- `DpdHeadword.inflections_list_all` yields `""` entries when either inflections column is empty — filter empty strings before using inflections as dict keys or set members.
- `uv add` / `uv remove` sync only the default groups and uninstall the `tools` group. Always pass `--no-sync`, then run `uv sync --all-groups`.
- For files under `gui2/`, `tests/` or `tools/cst_source/`, plain `uv run pyright <file>` analyses nothing (all are in `[tool.pyright].exclude`) yet prints "0 errors". Use `uv run pyright --project /dev/null <file>`. Lint `tools/cst_source` with `uv run ruff check --no-force-exclude <file>` (same flag for `ruff format`).
- Never `ruff format` `.json` fixtures — it adds trailing commas that break parsing.

# Localized Rules (local fork)

## Project Overview
Fork of the Digital Pāli Dictionary (DPD) database repository serving as the central development and synchronization hub for Russian (RU) and SBS localized versions.

## Corrections To The Upstream Rules Above
These lines win over the upstream part of this file. They stand here so that a sync does not undo them.
- **Flet docs:** `resources/flet-docs` does not exist in this fork; use Context7.
- **Tests:** never run the full test suite or a bare `uv run pytest -m slow`. Run the affected test files by name, e.g. `uv run pytest tests/test_<feature>.py -m slow`. Where a rule asks for the full suite (removing a dependency), ask the owner to run it.
- **Fork CI:** `.github/workflows/fork_checks.yml` runs a named list of test files. Add a new fork test file to it if the
  test needs no database, `config.ini` or submodules. It always runs on Linux (`ubuntu-latest`), never on macOS runners.
- **Lint scope:** lint, format and type errors in a file you edit are in scope, old ones too. This is the one exception to the Request Scope Boundary below.

## Local additions to DPD Database Model
Key additions: `SBS` (SBS study tools data), `Russian` (Russian translations), `Sinhala` (Sinhala translations).
Existing tables have extra `*_ru` columns (e.g., `root_ru_meaning`, `html_ru`). 
**`DpdHeadword` additional relationships:** `.ru` → `Russian`, `.sbs` → `SBS`

## Use Path from Pathlib
- For local development, use Path for anything related to filepaths, not os. Use files: `tools/paths_ru.py` ; `tools/paths_dps.py`

## GitHub Issue Reference Mapping
- "local issue #" refers to https://github.com/sasanarakkha/dpd-db-sbs.

## Connection With study-tools
`scripts/bash/update_decks.sh` builds the Anki decks and CSVs and copies them for release into the sibling repo `../sasanarakkha/study-tools`. Before renaming an output file, or changing a path or a script named here, search both repos for the old name and change them together:
- `scripts/bash/move_class.sh` and `move_decks.sh` copy and rename release files into study-tools `temp-push/`. The released CSVs have no header line: the two scripts remove it from the seven files that have one, and the files in `temp/` keep theirs. The release names are also in study-tools `tools/for_release.py` and in the download links in study-tools `docs/`. No script copies `patimokkha-learning.apkg` and `sbs-daily-chanting.apkg`: replace them in `temp-push/` by hand.
- `anki_csv.py`, `anki_class_grammar.py` and `pat_for_anki.py` write study-tools `docs/5-anki/field-lists/field-list-*.md`; `sbs_anki_fields_check.py` reads them.
- `sbs_anki_templates.py` writes the pages in study-tools `docs/5-anki/templates/`.
- `pat_for_anki.py` reads study-tools `data/patimokkha_word_by_word.tsv`, which is edited there.
- `update_decks.sh` runs study-tools `scripts/upload.sh` and `scripts/upload_asset.sh`.

The paths are in `tools/paths_dps.py` and at the top of the two move scripts. The matching section in study-tools `AGENTS.md` is "Files Used by dpd-db"; change both.

## Corrections Of Database Content
A correction of a headword, Russian or SBS row that the owner names, or that a reader suggested, goes through the skill `/edit-db`
(`kamma/edits/guide.md`), also inside a kamma thread. Do not write such a correction with SQL or a script of your own. Earlier
decisions of the owner are in `kamma/audit/decisions.md`.

Before a bulk write of generated values, show the owner a sample of the real values, not only counts: a rule that looks
right can give values the owner rejects.

## Roadmap
`kamma/roadmap.md`: before you report work as done, update it as the rules at its top say. Asked what is next, follow them too.
It names every draft in `kamma/drafts/` and every thread in `kamma/threads/`. The pre-commit hook `roadmap` stops a commit
where the two do not match, and counts this in `.git/roadmap_check.log`.

## Shadow Files & Sync Templates
- "Shadow" (`*_ru.py`, `*_sbs.py`, `*_dps.py`, `*_ta.py`) or "unique" files MUST have corresponding sync documentation in `kamma/upstream_sync/`.
- **Shadow Documentation Gate:** Any new, renamed, moved, or reclassified shadow/local copy MUST update registry.json with its metadata (sync_rule, local_changes, watch_for) in the same change. Do not report the work complete until `uv run python3 kamma/upstream_sync/scripts/validate_registry.py` passes. The same applies when you change the behaviour of a file that has a description there: compare its `local_changes` and `watch_for` with the new code and correct them in the same change. Also search `registry.json` for the feature you changed: another file's entry may describe it.
- **Single Category Rule:** one local path may appear in exactly one registry category. Use `russian_copies` only for Russian-only shadows, `sbs_copies` only for SBS-only shadows, `tamil_copies` only for Tamil-only shadows, and `dps_copies` for mixed/shared RU/SBS/Tamil/DPS fork shadows or local upstream shadows that do not belong cleanly to one locale.
- The `Category` of a shadow file in `registry.json` must match its logical folder/locale. Do not rely on memory or chat context; update the registry while making the code change.

## Engineering Standards
- **Request Scope Boundary (Hard Stop):** Only implement the exact change
  explicitly requested by the user. Do not make adjacent improvements,
  cleanups, restorations, formatting changes, test rewrites, dependency
  changes, workflow changes, or "while here" fixes unless the user explicitly
  asked for them.
- If an unrequested edit appears useful, necessary, safer, or required to make
  progress, HARD STOP before editing. Explain the out-of-scope edit, why it is
  needed, which files or behavior it would affect, and ask for explicit
  approval. No approval means no change; either continue with an in-scope
  approach or report the blocker.
- Do not infer permission from urgency, broken nearby code, failing unrelated
  tests, quality preferences, or previous similar work. Scope expansion always
  requires explicit user approval first.
- **Surgical Logic Layering**: Avoid rewriting core logic in shadow copies. Layer localized changes (RU/SBS) clearly on top of the original structure for easy sync.
- **Namespace Isolation**:
  - **Tier 1 (Upstream copy)**: Exact upstream name, NO markers.
  - **Tier 2 (Shadow copy) / Tier 3 (New)**: Add a single locale suffix (`_ru`, `_sbs`, `_ta`, `-ru`, `-sbs`). In mixed `*_dps.py` files, use `_dps` or `-dps` ONLY for logic shared by both, or non of them.
  - **No Double-Marking**: Never add a suffix if the name already has an intrinsic marker (e.g., `RPD`, `Ru`). Never use both a prefix and a suffix.
  - **HTML IDs**: Always prefix with `ru_`, `sbs_`, `dps_`, or `ta_`.
- **Clean Codebase**: Prefer modular abstractions. Use modern type hints and pathlib. Remove unused dependencies. Code style guides are in `conductor/code_styleguides/`.
- **UI Migrations**: When migrating UI or logging (e.g., to `printer.py`), perform a "runtime sweep" to catch undefined variables (`NameError`) in callbacks or rarely-triggered code paths.
- **Path Anchoring**: Internal module paths MUST be anchored to `__file__` (e.g., `Path(__file__).resolve().parent`) to ensure they resolve correctly regardless of the process CWD.
- **Side-Effect-Free Imports**: Avoid heavy initialization (directory creation, network calls, large file reads) at module level. Defer these to runtime (e.g., inside `main()` or via lazy-initialization) to ensure clean test isolation and predictable import behavior.

## Refactoring Safety
- **Zero-Network Regression Harness**: When refactoring complex logic that depends on external APIs (e.g., AI providers), establish a regression harness using recorded fixtures (goldens) to ensure behavior is preserved byte-for-byte before proceeding with the architectural split.

## Clean Root Folder Protocol
- The repository root is NOT a scratch area. Never create ad hoc scripts, logs,
  transcripts, dumps, downloaded files, generated reports, test probes, or
  temporary artifacts in the root directory.
- All temporary or scratch work MUST live under `temp/`, preferably in a
  descriptive subdirectory such as `temp/<task_name>/`.
- `temp/` is disposable trashcan storage, not project memory. Temporary files
  that have fulfilled their purpose MUST be deleted before the final response.
  Do not keep temporary files for handoff; durable state belongs in the
  appropriate tracked file, such as a test, source file, `kamma/threads/*`, or
  project documentation.
- All tests MUST live under `tests/` or an existing nested test package inside
  `tests/`. Do not create root-level `test_*.py`, probe scripts, fixtures, or
  test output files.
- Before reporting work complete, run `git status --short` and verify there are
  no new root-level untracked scratch files. Move or remove agent-created
  scratch files before the final response.
- Run `tests/test_shadow_cleanup.py` during Sync/Cleanup to identify orphaned files. Delete unused files with `git rm`; git history keeps them, so there is no archive folder.
- Re-map or promote STILL IN USE orphans in `kamma/upstream_sync/registry.json`.

## Commit Scope
- When planning, preparing, or discussing commits, never suggest staging or
  committing `resources/` submodule pointer changes unless the user explicitly
  asks for submodule updates. If `git status` shows dirty `resources/*`
  submodules, report them separately as excluded from the proposed commit scope.

## Atomic Rename Protocol
Renames/moves are atomic. You MUST:
1. `grep_search` the old name across the entire repository.
2. Update all imports, hardcoded paths, scripts, workflows, registries (`kamma/upstream_sync/registry.json`), and docs.
3. Run a final verification search to empirically prove zero stale references remain.
4. Stage every updated reference (imports, paths, scripts, docs) and `registry.json` **in the same commit** as the `git mv`. Never let a rename land in git while its registry documentation is still in the working tree.

## Blast-Radius Check (Shared Code)
When you change the **behavior, signature, return shape, or contract** of any
function/constant in a shared module (anything under `tools/`, or any module
imported in more than one place), you MUST:
1. `grep` the repo for every importer/caller of the changed symbol.
2. Read each call site and confirm it still works with the new behavior — do
   not assume; check the actual usage.
3. Run the tests and entrypoints that exercise those call sites, not just the
   file you edited.
4. List the dependents you checked in your completion report. If a caller
   cannot be verified (no test, no runnable path), say so explicitly.

A clean static check (`ruff`/`pyright`) on the edited file says nothing about
its callers. This applies even when the function name is unchanged — a
behavioral break is invisible to the pre-commit hook, which only checks staged
files.

## Economy & Cost Management
- NEVER re-run batch LLM processing for trivial changes like filename dates or field labels. Use local text manipulation (e.g., regex, rename) instead.

## Project Principles
- **Docs Sanctity:** `docs/` is upstream-only. Put local docs in `docs_rus/` or `kamma/`. For files in `docs/` that do not require translation, use the no-translate redirect pattern documented in `kamma/upstream_sync/guide.md`.
- **Translation queue notes:** before a note in `docs_translation_queue.md` says what a Russian page lacks or must change, read the Russian lines and screenshots it is about; the English page or diff alone is not enough.
- **Strict Parity:** For shadow copies, maintain strict logic parity with upstream. DO NOT introduce new solutions. Emulate upstream implementation exactly, only layering localized UI/data on top.
- **Templates:** Use standard Jinja2 (`{{ var }}`, `{% if %}`). Legacy Mako syntax (`${var}`, `% if`) is STRICTLY prohibited in localized templates.
- **Changes:** Must document tech stack changes in `kamma/tech.md` before implementation. Code changes must pass `uv run ruff check --fix` and `uv run ruff format`.

## Pre-Completion Validation (MANDATORY)

**Before reporting ANY Python code changes as complete, run ALL of:**
(on the changed files only, one command at a time, never in parallel and never on `.` or the whole repo; parallel pytest runs have used up the memory)

1. `uv run ruff check --fix <file>`
2. `uv run ruff format <file>`
3. `uv run pyright <file>` (files under `gui2/`, `tests/` or `tools/cst_source/` need `--project /dev/null`, see Repo Gotchas)
4. `uv run --with pyrefly pyrefly check --min-severity warn <file>`
5. `uv run pytest tests/test_<feature>.py -v` (for affected tests)
6. **If you created, renamed, moved, deleted, or reclassified ANY fork-local file** — this includes:
   - Shadow files (`*_ru.py`, `*_sbs.py`, `*_dps.py`, `*_ta.py`) → add/update in the correct `registry.json` copies category (`russian_copies`, `sbs_copies`, `tamil_copies`, or `dps_copies`)
   - New fork-specific files with no upstream counterpart → add the path to `unique_paths` in `registry.json`
   - Removed or moved files → remove or update their entry in `registry.json`. The same for a file you only stop tracking: it is still on your disk, so the validator passes here and fails on GitHub

   Then run:
   - `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`

**Do NOT report completion until all checks pass.** This is non-negotiable. Do not skip or defer these. Pyrefly errors are failures (the pre-commit hook blocks on errors only). Pyrefly warnings in files you touch should be fixed unless there is a good reason not to — e.g. the code is upstream-sourced and fixing it would break upstream parity, or another checker requires the flagged construct (pyright needs the `cast`). List every warning left in place, with its reason, in the completion report. Type safety is mandatory, not optional.
- **Verification:** Write tests for accurate data output (not UI components). Readme MUST be updated.
- **Research:** Always perform Google Search for framework/OS quirks.
- **Sync Tracking:** Only track and update exporters in the sync registry that contain localized data (Russian, SBS, or DPS-specific).

## Asking The Owner To Test

- **Ask only for what you cannot test yourself.** Webapp: start `uvicorn exporter.webapp.main_ru:app` on a free port and
  read `/search_json?q=<id>`. gui2: clone the folders and `dpd.db` into the scratchpad (`cp -Rc`, instant), set `PYTHONPATH`
  to the clone and assert that modules and database come from it. Start the app with `FLET_FORCE_WEB_SERVER=true` and
  `FLET_SERVER_PORT`, open it in headless Chrome, and call the real button handlers from a `page.run_task`. Delete the
  clone afterwards.
- Give exact things to test, never general ideas: the real word, ID, page address, command or button, what the owner
  should see, and what the fault looked like before. Not "open a word with several links" but "search `alagadda`
  (9115): two separate links".
- Find the examples yourself in the real database, opened read-only, and check first that each one shows the change. If
  the data has no example, say so instead of asking the owner to look for one.

## Pre-Commit Sanity Checks

This repo enforces quality via `.pre-commit-config.yaml` (ruff lint, ruff format, pyright, pyrefly). Install once per clone with `pre-commit install`; the owner can run `pre-commit run --all-files` for the whole repo, agents check only the files they changed. Static checks are necessary but NOT sufficient.

Before committing, especially after refactors or dependency changes:

- **Never try to ignore pre-commit hooks (e.g. via `--no-verify`).** All linting, formatting, and type-checking errors MUST be fixed locally before committing.
- **Run the app end-to-end at least once.** A clean `ruff`/`pyright` pass does not mean the code runs — import errors and runtime crashes won't show up in static checks.
- **Never name a module after a stdlib module** (e.g. `types.py`, `re.py`, `json.py`). If it's importable from the project root, it shadows the real one and breaks unrelated imports in confusing, cascading ways.
- **Double-check dependency names**, especially for SDKs with similarly-named packages (e.g. `google-generativeai` vs `google-genai` — these are different packages with different APIs).
- **Lazy (function-local) imports and bottom-of-file `# noqa: E402` imports are a circular-import smell, not a fix.** If you need one to make imports work, the module dependency graph has a cycle — restructure (e.g. extract shared code into a leaf module) rather than work around it.
- **Don't mutate shared module-level constants** (dicts/lists) at runtime — copy them first.
- **Check `finish_reason`/status fields on AI responses** before treating truncated output as a success.
