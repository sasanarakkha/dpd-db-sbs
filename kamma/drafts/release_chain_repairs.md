# Draft: repairs in the Russian release

Found 2027-01-01 by `/pipeline-improvement project release`. The owner agreed to all four on the same day. For `/kamma:quick`, before
the next Russian release. No GitHub issue.

## 1. DPD + RUS and DPD + SBS hold plain English DPD (first)

**Proof:** `dpd+rus-goldendict.zip` of `ru_v0.4.20261224` has no Cyrillic word in 890 MB of text (the same search finds 152,079 in the
first 20 MB of the local `ru-dpd`). The RUS and SBS zips have the same size. `.github/workflows/ru_release.yml` starts
`exporter/goldendict/main.py` for both (steps "Export GoldenDict & MDict for DPD + RUS" and "... DPD + SBS"). The sync of 2025-12-17
(`0db2acb5a`) took `show_ru_data` and `show_sbs_data` out of `main.py`; `exporter/goldendict/main_sbs.py` reads them.

**Change:**
- Start `main_sbs.py` in both steps, as DPD + TA does.
- `exporter/goldendict/sbs_templates/dpd_headword_sbs.jinja`, lines 11, 44 and 1278: show the class link, the button "sbs" and the
  SBS examples only with `show_sbs_data`. Today DPD + TA has them although its profile says no.
- Stop the release if the promised content is missing. `scripts/rus_exporter/zip_dpd.py` ends without an error even if there is
  nothing to pack.

**Not checked:** what else the local SBS dictionary (`make_dpd.sh`, `rebuild_db.sh`, profile `local_sbs`) shows after the change; it must
stay as it is. The time and disk space of two more runs of `main_sbs.py` on GitHub. The name inside DPD + RUS ("SBS fork").

## 2. Delete `.github/workflows/ru_release_kindle.yml`

GitHub shows no run of it (its list begins in May 2026). Its last line calls `check_disk.sh`, which it never makes, and it uploads
nothing. `ru_release.yml` makes the Kindle files. Change also `kamma/upstream_sync/registry.json`, the check for #63 in
`kamma/roadmap.md`, and the table "The chains" in `kamma/improve/project.md`. It is the only workflow that starts
`apply_all_corrections.py`, which finds no file there.

## 3. Old Russian family lists in the local build

`scripts/bash/make_ru_dpd.sh`, question "generate_components?": only the answer "no" starts
`scripts/build/families_to_json_ru.py`. Start it in both cases, after `generate_components.sh`. Known from the code, not from a build.

## 4. Wrong file name for Linux

`docs_rus/install/linux.md:44`: `ru-dpd.zip` becomes `ru-dpd-goldendict.zip`. Look for the same name in the lines around it.
