# Check five review questions about release, export and sync code

**Need:** CodeRabbit asked five questions and rated each "major". A miss could stop a release or a sync, or publish a wrong file.

1. `.github/workflows/ru_release.yml`: does `main_sbs.py` serve both profiles (`release_rus`, `release_sbs`) and write the files that `zip_dpd.py` expects?
2. `exporter/goldendict/export_epd_sbs.py`: does `epd_sbs.jinja`, with its includes, need any field of `d` besides `header` and `html_string`?
3. `kamma/upstream_sync/scripts/prep_analyzer.py`: do the manifest readers of `execute_sync.py` accept `target_exists: false`?
4. `scripts/rus_exporter/zip_dpd.py`: can `has_content` reject a valid Russian, SBS or Tamil export?
5. `scripts/rus_exporter/zip_dpd.py`: when the content check stops a run, can an older archive still be published?

**From:** the CodeRabbit review in the quick run on the Russian Apple Dictionary page, 2027-01-01.

**Not checked:** none of the five has been verified.
