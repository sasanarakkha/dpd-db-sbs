# Area plan: infra

Runs first after the pull. Every edit is literal and assigned to `sync-fast`. Target SHA: `8dd95f5c096465faea2bcfb9121b76b18268f52c`.

## State after the pull (from `execute_sync.py`)

The pull restores every upstream path into the worktree, then puts registered and `no_sync_files` paths back to the
pre-pull commit. It is unstaged.

| File | State when this plan starts |
|---|---|
| `.gitignore`, `AGENTS.md`, `db/models.py` | Our own pre-pull version (`modified_upstream_files`): **no** upstream change is in them |
| `shared_data/reference_ru/abbreviations.tsv` | Untouched: no upstream file has this path |
| `shared_data/reference/abbreviations.tsv`, `docs/**`, `tools/**`, `tests/**`, `justfile`, `mkdocs.yaml` | Upstream's version, verbatim |
| 76 `docs/pics` files, cone scripts, `tools/fast_api_utils.py`, `tests/tools/test_fast_api_utils.py` | Deleted from the worktree |
| `kamma/`, `conductor/` | Our own version |

Structural refactor check: none found. No type hint, `pathlib`, printer or signature change in this area reaches a
shadow. Union-type propagation: none found.

If an anchor below is missing or not unique, stop and report. Do not adapt the edit.

## Edits

Items 1 to 4 touch different files and do not depend on each other.

### 1. `[x]` `.gitignore` (`sync-fast`)

a. Replace

```
gui2/data/pass1_auto_removed_*.json
```

with

```
gui2/data/pass1_auto_removed_*.json
gui2/data/pass1_stash*.json
```

b. Replace

```
/audio/mp3_errors

# --- DPS / SBS / RU UNIQUE patterns ---
```

with

```
/audio/mp3_errors
dpd.db.prev
*_contrib_worktree/

# web-agent-testers: screenshots, logs, browser state
/web-agent-testers/runs/
/web-agent-testers/run/
/web-agent-testers/report/

# --- DPS / SBS / RU UNIQUE patterns ---
```

### 2. `[x]` `AGENTS.md` (`sync-fast`)

`CLAUDE.md` is a symlink to this file. Edit `AGENTS.md` only.

Insert this one line directly after the line that starts with ``- gui2 runs **Flet 1.0.1**.`` (the last line of `## Flet`),
keeping the blank line before `## Context7`:

```
- Flet 1.0 `page.run_task` accepts only an `async def` function; a lambda that returns a coroutine raises `TypeError`, and a page whose session has left raises `AttributeError`. Test fakes of `run_task` must raise the same `TypeError`.
```

### 3. `[x]` `shared_data/reference_ru/abbreviations.tsv` (`sync-fast`)

Replace these strings, quotes included. Each occurs exactly once. Change nothing else; `in comps` and `interr` keep the
owner's wording.

| Row | Old | New |
|---|---|---|
| `ANt` | `"Aṅguttara Nikāya Tīkā"` | `"Aṅguttara Nikāya Ṭīkā"` |
| `DHPa` | `"Dhammapada Aṭṭhakathā,"` | `"Dhammapada Aṭṭhakathā"` |
| `DHPa` | `"Дхаммапада Подкомментарий"` | `"Дхаммапада Комментарий"` |
| `MN` | `"Majjhimā Nikāya"` | `"Majjhima Nikāya"` |
| `MNa` | `"Majjhimā Nikāya Aṭṭhakathā, Papañcasūdanī"` | `"Majjhima Nikāya Aṭṭhakathā, Papañcasūdanī"` |
| `VMVt` | `"Vimativinodanī Tīkā, Vinaya sub-commentary"` | `"Vimativinodanī Ṭīkā, Vinaya sub-commentary"` |

Then restore the 5 empty fields (tabs) of the last row, `YAM`, with this command:

```
uv run python3 -c "from pathlib import Path; p=Path('shared_data/reference_ru/abbreviations.tsv'); s=p.read_text(encoding='utf-8'); o='\"Yamakapāḷi\"\n'; assert s.count(o)==1; p.write_text(s.replace(o, '\"Yamakapāḷi\"'+'\t'*5+'\n'), encoding='utf-8')"
```

### 4. `[x]` `db/models.py` (`sync-fast`)

Four edits in one file. Do not merge or restore the file from upstream.

a. Remove the import that edit d makes unused. Replace

```python
from sqlalchemy import DateTime, ForeignKey, Index, and_, case, null, or_
```

with

```python
from sqlalchemy import DateTime, ForeignKey, Index, and_, case, null
```

b. Replace

```python
    @cached_property
    def dhamma_gift(self) -> str | None:
```

with

```python
    @cached_property
    def sc_now_link(self) -> str | None:
        if self.sc_code:
            return f"https://suttacentral.now/{self.sc_code.lower()}/en/sujato"
        else:
            return None

    @cached_property
    def dhamma_gift(self) -> str | None:
```

c. Replace

```python
    @cached_property
    def sc_vagga_link(self) -> str | None:
```

with

```python
    @cached_property
    def epitaka_code(self) -> str | None:
        """The code an ePitaka sutta link carries, or None.

        It is the DPD code, which follows the CST numbering that ePitaka's texts
        follow. The SuttaCentral code is off by one or two in the Saṃyutta and
        Aṅguttara nikāyas, so it is not used. Group pages (saṃyutta, nipāta,
        vagga, paṇṇāsaka) have no sutta to open.
        """
        if self.is_samyutta or self.is_nipata or self.is_vagga or self.is_pannasaka:
            return None
        code = (self.dpd_code or "").strip().lower()
        return code or None

    @cached_property
    def epitaka_link(self) -> str | None:
        """A link that opens this sutta in the ePitaka app, or None."""
        if not self.epitaka_code:
            return None
        return f"epitaka://sutta?code={self.epitaka_code}"

    @cached_property
    def epitaka_web_link(self) -> str | None:
        """The same sutta as a web link, for pages whose reader program only
        hands web links to the system (GoldenDict). epitaka.org shows a page
        with an Open App button, and Android opens the app directly."""
        if not self.epitaka_code:
            return None
        return f"https://epitaka.org/app/sutta?code={self.epitaka_code}"

    @cached_property
    def sc_vagga_link(self) -> str | None:
```

d. Replace

```python
    def sutta_info_count(self) -> int:
        db_session = object_session(self)
        if db_session is None:
            raise Exception("No db_session")

        return (
            db_session.query(SuttaInfo)
            .filter(
                or_(
                    DpdHeadword.lemma_1 == self.dpd_sutta,
                    DpdHeadword.lemma_1 == self.dpd_sutta_var,
                )
            )
            .count()
        )
```

with

```python
    def sutta_info_count(self) -> int:
        all_names: set[str] = {self.dpd_sutta}
        if self.dpd_sutta_var:
            for alias in self.dpd_sutta_var.split(";"):
                alias = alias.strip()
                if alias:
                    all_names.add(alias)
        db_session = object_session(self)
        if db_session is None:
            return 0
        return (
            db_session.query(DpdHeadword)
            .filter(DpdHeadword.lemma_1.in_(all_names))
            .count()
        )
```

## Verify

None of these commands opens `dpd.db`. The tests use unsaved `SuttaInfo` objects or an in-memory database.

### 5. `[x]` Group A, after items 1 to 3 (`sync-fast`; run in parallel)

| Command | Pass |
|---|---|
| `git check-ignore -v gui2/data/pass1_stash_x.json dpd.db.prev x_contrib_worktree/ web-agent-testers/run/x` | 4 lines |
| `grep -c 'page.run_task. accepts only' AGENTS.md` | `1` |
| `test -L CLAUDE.md && echo symlink` | `symlink` |
| `grep -cE 'Majjhimā\|Nikāya Tīkā\|nodanī Tīkā\|Aṭṭhakathā,"\|Дхаммапада Подкомм' shared_data/reference_ru/abbreviations.tsv` (in the shell, write each `\|` as a plain pipe) | `0` |
| `uv run python3 -c "from tools.paths_ru import RuPaths; from db.lookup.help_abbrev_add_to_lookup_ru import read_tsv_as_dict_with_different_key_ru as r; print('ok', len(r(RuPaths().abbreviations_tsv_path, 5)))"` | `ok` and a number, no `IndexError` |
| `git diff --stat 8dd95f5c096465faea2bcfb9121b76b18268f52c -- shared_data/reference/abbreviations.tsv` | no output |

The fifth command reads the TSV only. Never run `help_abbrev_add_to_lookup_ru.py` itself: it writes to `dpd.db`.

### 6. `[x]` Group B, after item 4 (`sync-fast`; run in parallel)

- `uv run ruff check db/models.py`
- `uv run ruff format --check db/models.py`
- `uv run pyright db/models.py`
- `uv run --with pyrefly pyrefly check --min-severity warn db/models.py`

### 7. `[x]` Tests, after groups A and B (`sync-fast`; one command)

```
uv run pytest tests/db/test_sutta_info.py tests/db/test_sutta_info_epitaka_link.py tests/db/lookup/test_help_abbrev_add_to_lookup.py tests/tools/test_docs_update_abbreviations.py -q
```

Pass: exactly one failure, `test_sutta_info_tbw_range_code_has_no_hyphen_in_book_folder`. It fails today too: `tbw` reads
`link_url` from `config.ini` (`https://buddhas-words.sbs.rocks/` here), and the test expects upstream's fixed address.
Any other failure: stop and report.

## Results of running the checks now (2026-12-23, before the pull)

- Group A fails as expected on the unedited files: 0 ignore lines, `0`, `5`, `IndexError`, and a TSV difference.
  The symlink check passes.
- Group B passes on the unedited `db/models.py`.
- Tests (without `test_sutta_info_epitaka_link.py`, which arrives with the pull): 57 passed, 2 failed. One is the `tbw`
  failure. The other is `test_make_abbreviations_md_golden_master`: the owner's TSV edits do not match the fixture.
  The pull fixes it: upstream's fixture matches upstream's TSV (checked).
- All of item 3 and item 4 were simulated on scratch copies. The TSV has 7 fields in every row and differs from upstream's
  English columns only in `in comps` and `interr`. The model passes ruff, and in memory the links and
  `sutta_info_count` (a `b; c` variant) return the right values. Pyright runs on the real file only after the edit.

## Upstream PR draft (do not open)

Open it from a branch of upstream's `main`, not from `sbs-ru`. Title (add an issue number if there is one):

```
abbreviations: fix typo in "in comps", correct examples in "interr"
```

Body:

```
Two small fixes in `shared_data/reference/abbreviations.tsv`, explanation column:

- `in comps`: "Usually acts as part of a compoun" -> "Usually acts as part of a compound"
- `interr`: "Has the nature of asking a question. (who? how? perhaps? how many?)" -> "Has the nature of asking a question. (e.g. who? what? which? how many?)"

"perhaps?" is not an interrogative pronoun, and the row's examples are kiṃ, kissa and kittaka.

`docs/abbreviations.md` and `tests/tools/test_docs_update_abbreviations_fixtures.json` contain the same text and are updated to match.
```

## Not in this plan

- `mkdocs_ru.yaml`, `docs_rus/**` and the new pictures: Docs Track (findings/infra.md sections 7 and 8).
- `tests/gui2/test_main.py`: gui2 area.
- `prep_analyzer.py` rename detection (`--no-renames`): retrospective candidate; needs owner approval.
- Submodule pointers under `resources/`: excluded from commits.
