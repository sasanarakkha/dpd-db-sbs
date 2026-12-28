# Spec: Three leftovers from the wrong-results thread (#62)

- **Status:** draft, not approved. Nothing below is implemented.
- **Issue:** https://github.com/sasanarakkha/dpd-db-sbs/issues/67
- **Origin:** `review.md` of `20261227_wrong_results`, 2026-12-27. All faults are older than that thread.
- **To start:** move this folder to `kamma/threads/` after approval and write `plan.md`.

## 1. Lapses are not reset in the DPS updater

`update_deck` in `scripts/export/dps_anki_updater.py` sets `card.lapse = 0`. The field is `card.lapses`, so nothing is
reset when a DPS card changes deck. The SBS updater had the same fault, fixed in #62. The run B review also reports it in
upstream's `exporter/anki/anki_updater.py`; if that is right, propose it upstream.

## 2. The Russian family builders ignore `make_tpr`

`db/families/family_idiom_ru.py` and `family_set_ru.py` do not run when only `make_tpr` is on. Upstream's builders do.
Not checked: whether the Russian TPR export needs these tables. Check that first; if it does not, close this item.

## 3. The Russian inflection title still translates the headword

On the Russian page, the inflection table of `sandhi` begins with "сандхи ¹ это i муж класс склонения". The Pāḷi word
should stay `sandhi`. #62 (B13) fixed the same fault in the grammar table only. Not checked: which code writes this title.

## Step to include in `plan.md`

- [ ] **Registry descriptions.** Compare `local_changes` and `watch_for` in
  `kamma/upstream_sync/registry.json` with the new code and correct them, for each changed file that has a
  description there. Here: `db/families/family_idiom_ru.py` and
  `db/families/family_set_ru.py` (item 2), and the file that writes the title (item 3), if it has one.
  Then run `uv run python3 kamma/upstream_sync/scripts/validate_registry.py`. A pass is not enough: the
  validator does not notice an outdated description. Repeat this step after every later change to these files, also
  one the owner asks for while testing.
