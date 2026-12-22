# tech.md — DPS Fork Tech Notes

## Tools & Platforms
- **Python 3.13** — database management, exporters, analysis pipeline, GUI, webapp, MCP server
- **Go 1.22+** — performance-critical modules (compound deconstruction)
- **SQLite + SQLAlchemy** — primary database and ORM
- **Flet** — cross-platform GUI for lexicographers
- **FastAPI + Uvicorn** — webapp API
- **MCP Python SDK / FastMCP** — Model Context Protocol server
- **TypeScript + WXT + Vite** — browser extension (Chrome/Firefox)
- **uv** — Python package manager (never pip)
- **Ruff** — linter and formatter
- **ty** — type checker
- **Pytest** — testing framework
- **Typst** — PDF generation
- **kindling** (`exporter/kindle/kindling-cli`, pinned v0.45.6) — compiles the Kindle MOBI for both the upstream and the Russian exporters, replacing the old Amazon converter binary and the macOS Calibre fallback (both removed). The binary is gitignored: CI downloads it with a sha256 check; locally download the `kindling-cli-mac-apple-silicon` (or `-mac-intel`) release asset to that path and `chmod +x` it.
- **antigravity-cli (agy)** — AI model transport provider for the analysis pipeline (uses stdin transport).

## Who This Is For
Internal development, with occasional external contributors submitting data via the
GUI onboarding workflow.

## Constraints
- **Strict Shadow Parity**: Files in the `strict_shadow` category (`registry.json`) must maintain strict logic parity with upstream equivalents. No new solutions, only layered localization.
- **Namespace Isolation**: Follow the three-tier naming convention for all localized shadow copies:
    - **Tier 1 (Identical)**: Unmarked names (upstream parity).
    - **Tier 2 (Modified)**: Mandatory locale suffix (`_ru`, `_sbs`, `_dps`, `_ta`).
    - **Tier 3 (New)**: Mandatory locale suffix.
    - **HTML IDs**: Always use a locale prefix (`ru_`, `sbs_`, `dps_`, `ta_`).
- **Inspired-by Files**: Files in the `inspired_by_upstream` category may diverge from upstream structure but must document the `divergence_reason` in the registry and document any local changes/watch items in the registry entry.
- **Upstream Sync Workflow**: All sync operations MUST follow the 4-stage workflow (plus the async Docs Translation Track) defined in `kamma/upstream_sync/guide.md`. One Opus orchestrator session covers Stages 1–3 and another covers Stage 4. It dispatches area analysis, area plans and difficult edits to `sync-pro` (`.claude/agents/sync-pro.md`), and literal edits and Docs Track translation to `sync-fast` (`.claude/agents/sync-fast.md`). Past owner rulings are in `kamma/upstream_sync/decision_history.md`. The async Docs Translation Track ensures `docs_rus/` stays in sync with `docs/` using the `check_docs_parity.py` tool.
- All changes must pass `ruff check --fix` and `ruff format` before completion.
- The root directory must stay clean. Never write temporary scripts, logs,
  probes, transcripts, dumps, generated reports, fixtures, or test output files
  to the repository root.
- All temporary or scratch artifacts belong under `temp/`. `temp/` is
  disposable trashcan storage: delete temporary files once they have fulfilled
  their purpose. Anything that must survive belongs in an appropriate tracked
  source, test, `kamma/threads/*`, or documentation file instead.
- All tests belong under `tests/` or an existing nested test package inside
  `tests/`.
- **Atomic Rename Protocol**: Renames/moves are atomic. All imports, paths, scripts, registries, and docs MUST be updated and staged in the same commit as the `git mv`.
- **Mandatory UI Tooling**: All Python scripts MUST use `tools.printer` (`pr`) for console output (UI, status, timing) instead of standard `print()`. Use `pr.tic()` / `pr.toc()` for script-level timing and `pr.bip()` / `pr.yes()` etc. for step-level timing. Standard `print()` is only allowed for outputting structured data intended for piping or when explicitly marked as debug (e.g., using `icecream`).
- Releases are time-boxed to Uposatha days (~monthly).
- **Pali Class grammar data**: the deck source lives in tracked TSVs at
  `shared_data/pali_class/grammar/` (one per former Google Sheet, plus
  `sheet_order.txt` for row order). The data is agent-maintained; the Google
  Sheet downloader is retired to `scripts/dps_archive/download_grammar.sh`.

## Git Hygiene — `resources/` submodules never show as dirty
The 11 `resources/*` submodules collect generated or accidental edits inside their own
working trees (release zips, `.DS_Store`, downloaded JSON, patched vendored scripts).
They are not our work and must never appear in `git status`, a diff, or a commit.
The suppression is **local git config, not a tracked file** — nothing to commit:

```bash
for p in $(git config -f .gitmodules --get-regexp '^submodule\..*\.path$' | awk '{print $2}'); do
  git config --local "submodule.$p.ignore" dirty
done
```

- It writes `.git/config` (`submodule.<path>.ignore = dirty` ×11) and nothing else — no
tracked file changes, `.gitmodules` and the registry stay at upstream content.
- **It is not cloned**: run the one-liner once in every fresh clone. If `git status` shows
`resources/*` entries, this is the fix.
- `dirty`, never `all`: hides working-tree noise while still surfacing a real submodule
commit-pointer bump, so submodule updates can never be silently lost.
- Only status reporting changes: the files inside the submodules stay on disk untouched.
- VS Code ignores this and lists each submodule as its own repo — use
`"git.detectSubmodules": false` there. Zed needs nothing: it just shells out to
`git status --porcelain=v1 --untracked-files=all`, so the config covers it.

## Resources
- Upstream repo: github.com/digitalpalidictionary/dpd-db
- Fork repo: github.com/sasanarakkha/dpd-db-sbs
- SBS recitations: github.com/sasanarakkha/pali-english-recitations
- DPD Pāḷi courses: github.com/digitalpalidictionary/dpd-pali-courses
- Study tools: github.com/sasanarakkha/study-tools

## What the output looks like
- SQLite `.db` file with all tables including `Russian` and `SBS`
- Dictionary packages: `.zip` for GoldenDict/MDict, `.mobi` for Kindle, `.kobo`, `.pdf`
- Anki `.apkg` decks exported to the study-tools repo
- A running FastAPI server and Flet GUI for interactive use
