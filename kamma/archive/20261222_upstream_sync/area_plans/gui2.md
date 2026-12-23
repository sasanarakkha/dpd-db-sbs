# Area plan: gui2

Runs last (infra, webapp, exporters, gui2). Target SHA `8dd95f5c096465faea2bcfb9121b76b18268f52c`.

Items 1, 2 and 4 were tried on 2026-12-23 in a scratch copy of the post-pull tree that had no `dpd.db`. "Expected"
results below are measured there unless marked otherwise.

## State after the pull (from `execute_sync.py`)

| File | State when this plan starts |
|---|---|
| `gui2/main.py` | **Our old version, no upstream change in it.** It is in `modified_upstream_files`, so the pull restores it from the pre-pull commit. It is not a merge and has no conflict markers. The GUI may not work until item 1 is done |
| `tests/gui2/test_main.py` | Upstream's version; our three DPS edits are gone (`tests/` is not excluded from the pull) |
| All other changed `gui2/`, `tests/gui2/`, `tools/cst_source/` files, `tools/contrib_notice.py` | Upstream's version, verbatim |
| `tools/fast_api_utils_dps.py`, `gui2/dps_*.py`, `gui2/data/*_deva.json` | Untouched |
| `tools/fast_api_utils.py`, `tests/tools/test_fast_api_utils.py`, `gui2/data/pass1_auto_ap.json` | Deleted by the deletion pass: none of them is protected |

Structural refactor check: in `main.py`, upstream turned the inline view lambdas into `_make_*` methods with local
imports; item 1 mirrors that for DPS. No `dps_*` file needs a structural change. Union-type propagation: none found.

## Edits

### 1. `[x]` `gui2/main.py` (`sync-pro`)

**Starting file.** Replace our version with upstream's, then add the deltas. Do not use `git merge-file`; it gives
8 conflicts.

```
git show '8dd95f5c096465faea2bcfb9121b76b18268f52c:gui2/main.py' > gui2/main.py
```

Our old text stays readable with `git show 'HEAD:gui2/main.py'` until the Sync commit. Copy blocks a, b, e and g from it.

**DPS deltas, all of them, in file order:**

| | Delta | Place in upstream's file |
|---|---|---|
| a | Import `DpdTextField` from `gui2.dpd_fields_classes`; import `start_dpd_server` from `tools.fast_api_utils_dps` | Among the existing `gui2` and `tools` imports |
| b | Font scaling block, from `# DPS local: runtime font scaling` to `DpdTextField.__init__ = _dpd_tf_init_scaled`, unchanged | After the `if TYPE_CHECKING:` block, before `# Tab order must match` |
| c | `"DPS"` as the last entry (index 17), with its comment | End of `TAB_LABELS` |
| d | `"DPS": "Edit the Russian and SBS data of a word."`. Without it `build_ui()` raises `KeyError` and the GUI does not open | End of `TAB_TOOLTIPS` |
| e | DPS shown right after Pass2Add: the `order` lines with their comment | Replaces `return list(range(len(TAB_LABELS))), frozenset()` in `tab_selection()` |
| f | `17` | End of `_WARMUP_TAB_ORDER` |
| g | Inter font on `theme` and `dark_theme`, `ThemeMode.SYSTEM`, with our comment | Replaces upstream's theme lines and "Stated rather than inherited" comment, down to `ThemeMode.DARK` |
| h | `17: self._make_dps` | End of `_view_builders` |
| i | New method `_make_dps()`: import `DpsView` inside it, return `DpsView(self.page, self.toolkit)`, like its siblings | After `_make_inflection_templates()` |
| j | Call `start_dpd_server()` with its timing print and a "DPS local" comment | In `main()`, directly after the `App initialized in` print. Not in `run_app()` |

Mark each addition "DPS local", as now. Keep everything else exactly as upstream.

**Intended behaviour.** All upstream features work; the DPS tab sits after Pass2Add; Update DB there still opens
`http://127.0.0.1:8080/sbs/`; the GUI starts that server once the window is up. The contributor-server code stays inactive.

**Verify.** `git diff --no-index` between upstream's file and ours shows only deltas a to j. Then checks A to C.

### 2. `[x]` `gui2/main.py` typing edits (`sync-pro`) - approved: keep

Re-apply our existing typing-only edits to the item 1 result: `ft.Event[ft.TextButton]` on `_on_submit_data`,
`_on_check_updates` and `_run_update`; `cast(list[ft.Control], ...)` on the confirm dialog's actions; `getattr(view, "...")`
on the 7 Ctrl+S calls; `_close_shortcuts_dialog()`; `cast` on the Pass1Auto controller, `dpd_fields` and the tab label;
`profiler: cProfile.Profile | None = None` and its guard. No behaviour change. If done, add them to the `gui2/main.py`
`local_changes` in the registry.

### 3. `[x]` Confirm the deletions (`sync-fast`)

Run `ls tools/fast_api_utils.py tests/tools/test_fast_api_utils.py gui2/data/pass1_auto_ap.json`. Expected: three
"No such file" lines. If one still exists, delete that file with plain `rm`; do not stage.

### 4. `[x]` `tests/gui2/test_main.py` (`sync-fast`)

Before the edits, each anchor must occur exactly once. If not, stop and report.

a. Replace

```
    "Infl",
]
```

with

```
    "Infl",
    "DPS",
]
```

b. Replace

```
    assert visible == list(range(len(TAB_LABELS)))
```

with

```
    # DPS local: index 17 (DPS) is shown right after Pass2Add (index 7).
    expected = [i for i in range(len(TAB_LABELS)) if i != 17]
    expected.insert(expected.index(7) + 1, 17)
    assert visible == expected
```

c. Replace

```
from gui2.translations_view import TranslationsView

# Tab index -> (view class, the handler its Clear button's on_click calls).
```

with

```
from gui2.translations_view import TranslationsView


@pytest.fixture(autouse=True)
def no_webapp_server_dps(monkeypatch: pytest.MonkeyPatch) -> None:
    """DPS local: main() starts the RU/SBS webapp; no test may launch it."""
    monkeypatch.setattr("gui2.main.start_dpd_server", MagicMock())


# Tab index -> (view class, the handler its Clear button's on_click calls).
```

**Do 4c before running this file.** Without it, tests that call `main(...)` start real `uvicorn --reload` processes on 8080.

## Verification

Run after items 1 to 4. A to F are independent and can run in parallel.

| | Command | Expected |
|---|---|---|
| A | `uv run ruff check gui2/main.py tests/gui2/test_main.py` | All checks passed |
| B | `uv run ruff format --check gui2/main.py tests/gui2/test_main.py` | 2 files already formatted |
| C | `uv run pyright --project /dev/null gui2/main.py tests/gui2/test_main.py` | Without item 2: 24 errors, all in `main.py` and all upstream's own; ours add none. With item 2: 0 |
| D | `uv run --with pyrefly pyrefly check --min-severity warn gui2/main.py` | Without item 2: 8 diagnostics, upstream's own. With item 2: 0 |
| E | `uv run pytest tests/gui2/test_main.py tests/gui2/test_server_lifecycle.py tests/gui2/test_contributor_tabs.py tests/gui2/test_ui_utils.py tests/gui2/test_paths.py -v` | 195 passed |
| F | `uv run pytest tests/gui2/test_dps_ai_service.py tests/gui2/test_dps_db_helpers.py tests/gui2/test_dps_field_mapping.py tests/gui2/test_dps_process_additions.py tests/gui2/test_dps_process_corrections.py -v` | 52 passed |

Then, also in parallel:

| | Command | Expected |
|---|---|---|
| G | `uv run pytest tests/gui2/test_dpd_fields_examples.py tests/gui2/test_pass1_add_view.py tests/gui2/test_pass1_add_controller.py tests/gui2/test_pass1_auto_controller.py tests/gui2/test_filter_tab_starter.py tests/gui2/test_books.py tests/tools/test_contrib_notice.py -v` | 88 tests, no failures (scratch: 80 passed, 8 skipped because `sc-data` was absent; they should run in the repo) |
| H | `uv run pytest tests/test_dps_imports.py -k gui2.main -v` | 1 passed, 14 deselected |
| I | `pgrep -fl uvicorn` | No process that was not there before E. Do not kill one you did not start |

### Do not run

| Test | Reason |
|---|---|
| `tests/gui2/test_preview.py` | Opens the live `dpd.db` through `get_db_session`, writable |
| `tests/gui2/test_inflection_templates_tab_view.py` | One test opens the live `dpd.db`, read-only: deselect `test_pattern_word_filter_matches_real_db_count` if the file is needed |
| `tests/test_dps_exporters_functional.py`, and `tests/test_dps_imports.py` without `-k gui2.main` | Import `exporter.webapp.main_ru`, which opens the live `dpd.db` writable and rewrites `static/dpd.css` |
| `gui2/main.py` itself | Opens the live database and starts the server; left to the user |

Consequence: `render_preview` and a real `App(page)` with the DPS tab are not covered here. The orchestrator's
`tests/smoke_test_sync.py` builds `App` with a mocked page, and the user covers the rest.

## For the user to check in Stage 4 (`uv run flet run gui2/main.py`)

1. The window opens, DPS is right after Pass2Add, and hovering over the tab shows its text.
2. DPS: load a word, Test, Update DB; the SBS preview opens in the browser with the unsaved Russian and SBS
   values. Cancel writes nothing and keeps the form; Save writes and clears it. (Changed 2026-12-23.)
3. Pass2Add: the preview now shows the inflection table and plays audio.
4. Fonts are still large and light/dark still follows the OS. The Sandhi tab's labels are slightly larger than before.
5. The DB tab opens with upstream's new default filter.

## Open question (answered: keep)

**Keep or drop the typing-only edits in `main.py` (item 2)?** The finding that led to "drop" was incomplete: it did not
say that our current `main.py` is type-clean (pyright 0, pyrefly 0), while upstream's has 24 pyright errors and 8 pyrefly
diagnostics. No commit hook checks types in gui2, so both choices can be committed.
- **Keep (recommended):** `AGENTS.md` asks for a clean `pyright --project /dev/null` on touched gui2 files. Cost: about
  58 changed diff lines to re-apply each sync.
- **Drop:** `main.py` differs from upstream only by the DPS deltas.

## Item 5 (added, approved): the bug below is fixed

`gui2/dps_view.py:435` reads `self._filter_radios.uid`, which Flet 1.0.1 does not have (confirmed: `AttributeError`).
With the Vib or Class filter selected, Clear All fails. After Update DB the data is already committed, but the message says
"Error updating DB". The bug predates this sync and no item here touches it.

## Execution results (2026-12-23)

- Items 1 to 5 done. `gui2/main.py` differs from upstream only by deltas a to j and the typing edits.
- **Item 5:** `_click_clear_all()` in `gui2/dps_view.py` now branches on the radio value and calls
  `filter_fields(VIB_FIELDS)` or `filter_fields(CLASS_FIELDS)`, as upstream's `clear_all_fields()` does. New
  `tests/gui2/test_dps_view.py`: 4 of its 5 tests failed before the fix, all 5 pass after.
- A, B: clean for all 4 touched files. E: 195 passed. F plus the new file: 57 passed. G: 88 passed. H: 1 passed.
  I: no uvicorn process before or after.
- C, D: `main.py` and `test_dps_view.py` have 0. `test_main.py`: pyright 0, pyrefly 2 warnings, both on upstream lines.
- Follow-up: the existing type errors in `gui2/dps_view.py` were cleared with type-only edits (event annotations, `cast`);
  pyright and pyrefly now report 0.
- `uv.lock` was not changed by any command.
