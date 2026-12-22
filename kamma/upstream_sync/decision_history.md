# Owner decisions from past syncs

Read this before deciding or asking anything (guide.md § Stage 2 step 2). If a ruling below covers the
case, mark it `DECIDED` and cite it. Ask again only if the facts differ. **The newest ruling wins.**

Sources, all under `kamma/archive/`: April = `sync_april_2026`, 1 June = `20260601_upstream_sync`,
12 June = `20260612_upstream_sync`, July = `20260709_upstream_sync`, November =
`20261105_upstream_sync`. `20260502_upstream_sync` recorded no owner decisions about code. `D` numbers
refer to each `dynamic_plan.md`.

## The main pattern

When the owner corrected a proposal, it was mostly for inventing a local exception. **If a path is not
registered, take upstream exactly**, even if the local version contains a fix. Local value is limited
to registered files, RU/SBS/Tamil features, and the owner's working tools.

## Settled: decide without asking

| Case | Ruling | Source |
|---|---|---|
| Unregistered file with a local edit or fix | Overwrite with upstream; suggest an upstream PR for a real fix | July D9, D10 |
| `exporter/analysis/` | Always upstream, verbatim (reversed the 1 June "keep local") | 12 June D1, July D9 |
| `audio/`, `docs/`, `scripts/*` upstream folders | Match upstream; remove stray local files, do not register them | July D11, D12 |
| New upstream GitHub workflow | Pull verbatim, whatever its trigger | July D13 |
| Upstream-deleted, unregistered tests | Delete to match | November D9 |
| Upstream renames a folder that has an RU shadow | Mirror the rename in the shadow | July D7 |
| `.gitignore` | Upstream for all its lines; keep the DPS/SBS/RU block and what tracked `.claude/` files need | April D1, 1 June A2, July D1, November D1 |
| `AGENTS.md` | Keep local; add only short rules for files or processes this fork maintains | April D2, 1 June A3, 12 June, July D3, November D2 |
| `db/models.py` | Apply upstream hunks; keep RU/SBS/Tamil/Sinhala tables and relationships | 1 June A1, 12 June, July D4, November D3 |
| `pyproject.toml` | Upstream wholesale; re-add only local-only dependencies still in use | 1 June, 12 June, July D6, November D5 |
| `tools/ai_models.json` | Always keep local | 1 June C, July D8 |
| `gui2/main.py` | Port upstream features; keep the DPS tab and `fast_api_utils_dps` | April D3, July D5, November D4 |
| Personal `gui2/data/*_deva.json` files | Never overwrite; only these files, not the whole folder | 1 June A.2 |
| English-only extras (RSS feed, English-branded docs header) | Skip on RU/SBS surfaces | 1 June |
| New upstream path attributes unused locally | Do not copy into `paths_ru.py` / `paths_dps.py` | 1 June |
| Upstream drops a dependency a local file uses | Port the file as upstream did, or retire it if unused | November D5 |
| Upstream retires a build step or submodule | Mirror upstream's replacement in RU scripts and workflows | November D8 |
| Optional cosmetic refactors not in the upstream diff | Skip | 12 June 2d |
| Tests during a sync | Targeted suites only, never the full suite | April, 12 June 2d |
| Links from RU pages | Point to the RU docs site and RU permalinks, not the English ones | November Q1, Stage 4 |

## Where the owner's answer added something: discuss similar cases

- **Behaviour the owner uses daily.** Upstream's new preview was accepted for Pass2Add, but the DPS tab
  must keep opening the RU/SBS page after saving (November D10).
- **Optional features for RU/SBS.** The agent suggested skipping one of four webapp features; the owner
  took all four (November D11).
- **Russian wording.** The owner chose proper three-form plurals and picks the exact phrases. Always
  show new RU strings (November D12).
- **Stopping or keeping an RU product.** The default offered was to keep the TPR export; the owner
  stopped it (November D7).
- **Large migrations or ports.** Flet 1.0 was adopted in full, while the Kindle port was split into its
  own thread (November D4, D6).
- **Live database changes** and **submodule removal** were approved explicitly (November D3, D8).
- **A real bug in unregistered upstream code that breaks our build.** July kept small Go deconstructor
  fixes as temporary local stopgaps, with an upstream issue drafted. This is the exception to the main
  pattern.

## Pending for the next sync

Stage 1 will report these five shadows against `1a74f64803a4a7c2fcae1e54b9447a1b79d68a7c`. All are
deliberate November skips. Add them to `reviewed_shadow_noops.json` with these reasons, rerun
`stage1.py`, then delete this section:
- `exporter/deconstructor/deconstructor_exporter_ru.py`, `exporter/grammar_dict/grammar_dict_ru.py`:
  only the English author name changed; RU has its own text (S8).
- `exporter/tpr/tpr_exporter_ru.py`: the download-list refactor is not used by RU (S9).
- `tools/degree_of_completion_ru.py`: only a docstring changed (S10).
- `tools/version_ru.py`: deliberate parity skip (November retrospective).

## Adding entries

At the retrospective, add each `RESOLVED` decision that could recur, and each `DECIDED` item the owner
objected to. Edit the existing row when a ruling changes. Keep this file under 100 lines.
