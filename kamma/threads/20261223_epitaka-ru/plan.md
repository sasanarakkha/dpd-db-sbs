# Plan: Russian DPD in ePitaka

GitHub issue: https://github.com/sasanarakkha/dpd-db-sbs/issues/52. Read `spec.md` first.

## Architecture Decisions

- **Try the MDX import first.** It needs no code. Phases 2 and 3 start only when the owner says the import falls short.
- **Write in place into the app's DB**, as `copy_to_sqlite_db` does in `exporter/tpr/tpr_exporter_ru.py`. No 1 GB mobile build is needed.
- **A separate dictionary, not merged fields.** The app lists any `dict_meta` row, so the English DPD stays untouched.
- **Refuse when the app is running** instead of closing and reopening it. Upstream's reopen command is Linux-only.
- **Reuse, do not copy:** `app_processes` and `APP_DPD_FILENAME` from `exporter/epitaka/epitaka_exporter.py`; `_strip_diacritics_mobile` from `exporter/mobile/mobile_exporter.py`; `make_ru_meaning_simpl` from `tools/tools_for_ru_exporter.py`. That last helper falls back to English when there is no `Russian` row, so filter out headwords without Russian before calling it.

## Phase 1: MDX import (owner, no code)

- [ ] Owner imports `exporter/share/ru-dpd-mdict.mdx` in ePitaka's dictionary settings and looks up `dhamma`, one inflected form (`dhammassa`) and one root.
  → verify: the owner reports whether Russian entries appear and read well
- [ ] Record the owner's verdict here: _not recorded_
  → verify: the verdict is "enough" (go to `/kamma:4-finalize`) or "falls short", with the reason (go to Phase 2)

## Phase 2: Exporter (only if Phase 1 falls short)

- [ ] Write `tests/exporter/epitaka/test_epitaka_exporter_ru.py` with small temporary DBs. Cover: grouping by clean lemma; `[пер. ИИ]` mark; headwords without Russian skipped; roots; rerun without duplicates; other dictionaries untouched; rollback on error; each refusal case (disabled, wrong name, missing file, wrong schema, app running).
  → verify: `uv run pytest tests/exporter/epitaka/test_epitaka_exporter_ru.py -v` fails because the module does not exist
- [ ] Write `exporter/epitaka/epitaka_exporter_ru.py`: one-sentence docstring, type hints, `pathlib`, all output through `tools.printer`.
  → verify: `uv run pytest tests/exporter/epitaka/test_epitaka_exporter_ru.py tests/exporter/epitaka/test_epitaka_exporter.py -v`, all pass
- [ ] Run the write step on a copy of the app's DB in `temp/epitaka_ru/`, then delete the copy.
  → verify: `dpd_headwords` and the 8 existing dictionaries keep their row counts; `dpd_ru` has one `dhamma` row; `PRAGMA integrity_check` is `ok`; `PRAGMA journal_mode` is `delete`

## Phase 3: Registration and real install (only after Phase 2)

- [ ] Add both new files to `kamma/upstream_sync/registry.json`: the script under `inspired_by_upstream` (upstream `exporter/epitaka/epitaka_exporter.py`, `sync_rule` `inspired_only`, with a `divergence_reason`), the test under `unique_paths`. On 2026-12-23 this file had uncommitted changes from another session: add only these entries and leave the rest alone.
  → verify: `uv run python3 kamma/upstream_sync/scripts/validate_registry.py` passes
- [ ] Add a short usage note to `scripts/rus_exporter/README.md`, including "rerun after every DPD update in the app".
  → verify: the command in the note runs as written
- [ ] Run the static checks on both new files: `uv run ruff check --fix`, `uv run ruff format`, `uv run pyright` (for the test, `uv run pyright --project /dev/null`), `uv run --with pyrefly pyrefly check --min-severity warn`.
  → verify: no errors; list any warning left in place, with its reason
- [ ] Owner sets `make_epitaka = yes` under `[exporter]` and adds `[epitaka]` with `db_path` (path in `spec.md`) to `config.ini`, then closes ePitaka. Then run `uv run python exporter/epitaka/epitaka_exporter_ru.py`.
  → verify: the owner looks up `dhamma` and one root in ePitaka, sees the "DPD Русский" card, and the English entry is unchanged
- [ ] Final check.
  → verify: rerun the Phase 2 tests; `git status --short` shows no scratch files from this thread
