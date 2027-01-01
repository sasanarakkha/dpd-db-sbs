# Draft: pack `ru-dpd-deconstructor2` for the Russian readers

Saved 2027-01-01 from the thread `20261231_improve_audit_first`. The owner agreed to do it with `/kamma:quick`, before the next
Russian release. No GitHub issue.

## Need

`exporter/deconstructor/deconstructor_exporter_ru.py` splits the entries for GoldenDict into two halves, `ru-dpd-deconstructor`
and `ru-dpd-deconstructor2`. Only the first is packed, so the readers get half of the word splits: the release
`ru_v0.4.20261224` has 426,243 entries, the local database 851,282. MDict is complete.

## Change

1. `tools/paths_ru.py`: a path for the folder `exporter/share/ru-dpd-deconstructor2/`.
2. `scripts/rus_exporter/ru_zip_goldendict_mdict.py`: pack this folder, too.
3. `.github/workflows/ru_release.yml`, step "Cleanup GoldenDict & MDict Intermediate Files": delete it, too.
4. A test that the zip holds both halves.

## Use the repair that is ready

The trial audit made a repair of the same script: it names a missing export and is written like the upstream model again. It is
in this folder (`zip_script.md`, `zip_script.patch`, `zip_script.tests.patch`), made for version `300c5b0fdb` of the script, and
fitted on 2027-01-01. Apply it first, then make the change above. The test file is new: add it to `fork_checks.yml`.

    cat kamma/drafts/ru_deconstructor2_packing/zip_script.tests.patch kamma/drafts/ru_deconstructor2_packing/zip_script.patch | git apply

If the audit has changed the script before, leave the repair out.

## Not checked

- How large the zip becomes, and whether the release on GitHub has enough disk space for it.
