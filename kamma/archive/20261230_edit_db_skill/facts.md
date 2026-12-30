# Facts for the edit-db skill

Checked on 2026-12-29 for the draft "Reader feedback in the edit skill of dpd-db". What is built and decided is in `spec.md`; where
the two differ, `spec.md` wins. Lines marked **Proposal** below were approved by the owner on 2026-12-30.

## 1. What exists already

Readers send corrections through five Google Forms. A script in dpd-pali-courses downloads all answers into one local file;
the `edit-all` skills of dpd-pali-courses and study-tools work from it. The rows for dpd-db wait there.

| What | Where (all in `../dpd-pali-courses/`) |
| --- | --- |
| Script | `kamma/edits/scripts/feedback.py` |
| The only file, with the only copy of the marks; git-ignored | `kamma/edits/feedback.tsv` |
| Pictures of the owner's notes; git-ignored | `kamma/edits/feedback_images/` |
| Shared rules of the edit skills | `kamma/edits/common.md`; for this subject the section "Feedback from the forms" |

- **Columns:** `id`, `repo`, `place`, `correction`, `details`, `sender`, `done`, `note`. `repo` says who corrects the row:
  `pali` (dpd-pali-courses), `sbs` (study-tools) or `dpd` (dpd-db). `done` is empty (open), `yes` or `no`.
- **The start of the id is the source.** For dpd-db: `vocab-` (form of the Anki decks and GoldenDict), `rus-` (form of the
  Russian dictionary), `note-` (the owner's own quick notes). A type the script does not know also goes to `dpd`.
- **`note-` rows** come from the owner's Apple notes. A weekly OpenBot task, outside the repos, adds them with
  `feedback.py add` and copies their pictures. The path after `picture:` in `details` starts at the root of dpd-pali-courses.
- **A note on a row** says what an earlier check found and what is left to do. The other two skills also hand rows over
  this way: they do their own part, then set `--repo dpd` with a note.

## 2. The rows that wait

Of 489 rows for dpd-db, 431 are closed as `yes`, 46 as `no`, and 12 are open:

| Kind | All | Open |
| --- | --- | --- |
| Decks: DHP 185, Vibhaṅga 42, Parittas 16 | 243 | 1 (Vibhaṅga) |
| GoldenDict 25, dpdict.net 1 | 26 | 0 |
| Source unknown: no type 121, `Anki` 28 | 149 | 3 |
| Russian dictionary | 68 | 5 |
| Moved over from study-tools (type `SBS`) | 1 | 1 |
| Notes of the owner | 2 | 2 |

The open rows. "Left to do" is the note on the row, or what was found for this draft where marked (*). None of it is
approved wording.

| id | Word | Left to do | Goes to |
| --- | --- | --- | --- |
| `vocab-2023-02-04T13:51:42` | `pati 3.3` (41723) | add an example for "before", or drop that meaning | headword |
| `vocab-2023-02-04T13:55:38` | `ajjhupekkhitar` (1389) | "who looks on with equanimity" instead of "observes indifferently" | headword |
| `vocab-2024-06-13T22:25:47-26` | compounds in `-kāma` | no note: check first whether `kammadhāraya > bahubbīhi` is wanted, and for which words | headword |
| `vocab-2024-10-15T07:47:40` | `ekāyana` (17738) | add the MNa glosses to `commentary` | headword |
| `vocab-2025-06-09T14:42:05` | `pattha 2` | remove `pattha` from `synonym` of `āḷhaka 1` and `2` (13313, 13314) | headword |
| `rus-2025-06-22T23:42:31` | `bāhā 1` (48317) | `рука`, without `предплечье` | Russian |
| `rus-2025-07-25T17:11:37` | `socati` (65126) | add `страдает` | Russian |
| `rus-2025-07-27T02:20:22` | `tiṇukkā` (30553) | `пучок травы, используемый как факел` | Russian |
| `rus-2025-07-28T05:07:42` | `ghaṭikā 1` (25447) | add `кусок` | Russian |
| `rus-2025-08-02T15:53:57` | `kalandakanivāpa` (20575) | `название парка в Раджагахе` | Russian |
| `note-2026-12-29T12:34:30` | `√muc 2`, root matrix | bold for the fully covered words. (*) Probably done: since the sync of 2026-12-23 `db/families/root_matrix.py` makes complete and partly complete words bold, and the matrix of `√muc 2` in `dpd.db` has bold words. The picture is older | program code of the main project |
| `note-2026-12-29T12:34:30-2` | `bodhisatta 2` (48685) | add examples from the Canon, in the context of sāvakamagga and Buddhamagga. (*) `example_1` and `example_2` are empty | headword |

The numbers change. Today's list, from the root of dpd-pali-courses: `uv run python kamma/edits/scripts/feedback.py list dpd`

## 3. Where each kind is corrected

| Row about | Place |
| --- | --- |
| meaning, grammar, root, construction, synonym, commentary, DPD example | table `dpd_headwords` (3.1) |
| the example on a DHP or Vibhaṅga card | table `sbs`: `dhp_source`, `dhp_sutta`, `dhp_example`; `vib_source`, `vib_sutta`, `vib_example` (3.2) |
| the example on a Paritta card | table `sbs`: `sbs_*_1` or `sbs_*_2`, whichever holds the chant (3.2) |
| the Russian dictionary | table `russian`: `ru_meaning`, `ru_meaning_lit`, `ru_notes`, `ru_cognate` (3.3) |
| roots, the abbreviations list, program code | no route for corrections here; tell the owner |

One suggestion can need more than one place.

### 3.1 DPD headword: the local database and the corrections file

- `gui2` writes a correction to `gui2/data/corrections_deva.json`, because `config.ini` names `deva` as a contributor
  (`gui2/save_router.py`). It does **not** write it into `dpd.db`; it only shows it on top.
- One entry per word, key `deva_<id>`: the headword columns of the form (not only the changed ones), `_changed` with the
  names of the changed columns, and `comment` for the reviewers of the main project (`gui2/corrections_manager.py`).
- `scripts/change_in_db/apply_all_corrections.py` puts all entries of the file into `dpd.db`. `scripts/bash/rebuild_db.sh`
  runs it too.
- `scripts/cl_dps/dpd-upstream-push-corrections` sends the file to the main project and then empties it. Only the owner
  runs it.
- One entry was waiting on 2026-12-29: `ānāpānassati` (11764), not from feedback.

Traps:

- `gui2` reads the entries once and rewrites the whole file at each save. A change made by another program while it runs is
  lost.
- `apply_all_corrections.py` writes every column of an entry, not only those in `_changed`. An old entry can overwrite newer
  values.
- An entry holds no dates, inflection tables or frequency data. A plain copy of the database row would bring them in.
- The push script takes the file as committed on `sbs-ru`, not the version in the working tree. It also sends and empties
  `gui2/data/additions_deva.json`.
- A rebuild loads the headwords from `db/backup_tsv/`. A correction survives while its entry is in the file. After the push
  it is safe only when the main project has accepted it and a sync has brought it back.
- Families, inflections and lookup are not updated by these steps; `scripts/bash/generate_components.sh` builds them, as
  part of the rebuild.

### 3.2 SBS table: only the local database

- **Tool:** `kamma/edits/scripts/sbs_sync.py` of dpd-pali-courses. It has the groups `dhp`, `vib`, `sbs_1` and `sbs_2`, and
  writes nothing without `--apply`. The backup of the touched rows is a separate step (`common.md` → Steps, Apply SBS).
- **Check after a change:** `uv run python db_tests/sbs_consistency_tests.py`
- **Survives a rebuild** only when `db/backup_tsv/backup_dps.py` ran before; `rebuild_db.sh` asks for it.
- `sbs_1` and `sbs_2` are also kept equal to pages of study-tools. A changed Paritta example can need the same change there.
- The DHP example is a copy: `scripts/change_in_db/dhp_examples_copy.py` fills only an empty `dhp_example` from the DPD
  example. A correction of the DPD example does not reach a filled one.

### 3.3 Russian table: only the local database

- Not part of the main project, so there is no corrections file. Saved to `db/backup_tsv/russian.tsv` by the same
  `backup_dps.py`; without it a rebuild loses the change.
- `ru_meaning` is the checked text, `ru_meaning_raw` the AI draft. All five open rows concern `ru_meaning`.
- Today the owner writes it by hand: `gui2`, DPS tab, "Update DB".
- The `translate` skill (`kamma/translate/pipeline.md`) works on batches. It has no command to set one approved value.

A corrected row reaches readers only with the next build or deck update, which the owner runs.

## 4. Links

What was found:

- From dpd-db `feedback.py` already works without a link:
  `uv run python ../dpd-pali-courses/kamma/edits/scripts/feedback.py list dpd --count`. It finds the file and the
  download addresses from its own real place.
- `sbs_sync.py` and `dpd_lookup.py` do not: they stop with `No module named 'kamma.edits'` until `kamma/edits/scripts`
  exists here. With that module path simulated, both ran in the environment of dpd-db.
- `decisions.py` in the same folder also needs `kamma/audit/decisions.md`, which dpd-db does not have.

**Proposal:** two links, made once from the root of dpd-db, after the lines in `.gitignore`:

```
mkdir -p kamma/edits
ln -s ../../../dpd-pali-courses/kamma/edits/feedback.tsv kamma/edits/feedback.tsv
ln -s ../../../dpd-pali-courses/kamma/edits/scripts kamma/edits/scripts
```

- In `.gitignore` add `kamma/edits/feedback.tsv` and `kamma/edits/scripts`, **without a slash at the end**: a pattern with
  a slash does not match a link. No link to the pictures is needed.
- **Upstream sync:** `kamma/` is in `no_sync_files` of `kamma/upstream_sync/registry.json`, so a sync leaves the links
  alone. `.gitignore` is a changed upstream file there: put the lines into the DPS block at the bottom, which every sync must
  keep, and check the description of `.gitignore` in the registry.
- **Where the skill itself lives:** `.gitignore` hides every folder named `skills` and `.agents/`. The two present skills
  are tracked through `.claude/commands/`, e.g. `.claude/commands/translate.md`, which points to a guide in `kamma/`. The
  same form fits here.
