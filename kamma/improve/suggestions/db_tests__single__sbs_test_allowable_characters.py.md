# db_tests/single/sbs_test_allowable_characters.py

Version: 5d8c54ff2f
Kind: change
Summary: One start now checks the SBS, Russian and root columns for characters that do not belong there, and names the rows, so that you can find and repair them.
Behaviour: The Russian and root columns are checked too (until now only SBS, unless you changed the code); every character comes with its rows; sutta numbers in `ru_meaning`, the mark [пер. ИИ] in `ru_notes`, (simpl) and (modif) in sources and the dash in names of suttas are no longer reported.
Live run: run, writes nothing
Audited by: Claude Opus 5.6, effort max, 2027-01-01

## What it does
Goes through our own columns and prints the characters that are not in the list of their column, for
example a Latin letter in a Russian word. You start it by hand. Upstream has the same script for its
columns: `test_allowable_characters.py`.

## Proposed changes
1. **The rows are named** — until now the script printed only the characters, for example `['ṁ']`, and
   you had to search for the word yourself. Now: `'ṁ' \u1e41 rows: 1 (78541)`. If a character stands in
   more than 100 rows, the first 100 are named; today that is one dash in the class translations.
2. **One start for all three tables** — for the Russian and the root columns you had to change lines in
   the code. All of them together take 1 second, the SBS columns alone took 6.
3. **Upstream's lists are used, not copied** — about 700 of the 1,090 lines were a copy of upstream's
   script, and six of its lists are newer there by now. Two of these concern us: names of suttas may
   have a dash, and `sbs_meaning` may have `+` and `ṣ` (no row has them today). 280 lines are left.
4. **Five normal forms are no longer reported**, because they hid the real finds: sutta numbers like
   SN56.11 (4,780 rows of `ru_meaning`), [пер. ИИ] (758 rows of `ru_notes`), (simpl) and (modif) (497
   rows of `class_source`), and the dash in names of suttas, which upstream allows (1 row).
5. **Two lists work as they were meant** — Cyrillic letters with a mark like `т̣` were allowed, but the
   mark was reported all the same; and for `class_extra` every word made of the letters e, x, t, r, a
   was right. Neither concerns a row of today.
6. **Dead code** — `test_allowable_characters_gui_dps`, made for the old GUI, which nothing calls, and
   the parts for `debug = True`, which printed the words: the rows are always named now.

Compared on all 934,354 texts of these columns: nothing else changes, and nothing new is reported.

## Checks before applying
- `git grep -n -w -e 'test_allowable_characters_gui_dps' -- ':!kamma'` finds only this script.
- `git grep -n -w -e 'check_root_db' -- ':!kamma'` finds, besides this script, only upstream's
  `db_tests/single/test_allowable_characters.py`, which has a function of its own with this name.
- `git log --oneline a5e075caf.. -- db_tests/single/test_allowable_characters.py tools/unicode_char.py`
  prints nothing.

## Tests
`tests/db_tests/single/test_sbs_test_allowable_characters.py` (new; add it to fork_checks.yml). "Left
over" is what remains of a text when the allowed characters of its column are taken out: the list stands
in `AllowableCharacters.sbs_data`, `ru_data` or `roots_ru_data`, the pattern comes from `join_allowed`.
The module has these names before and after the change.
- Every column in the three lists exists in its table (`SBS`, `Russian`, `DpdRoot`). Before and after.
- `class_example`, `eso me <b>attā</b>`: nothing left over; `pariyāyena; chattiṃsa`: `;`. Before and after.
- `ru_cognate`, `дверь`: nothing; `door`: all its letters. Before and after. (The open thread
  `20261116_ru-cognate` relies on this.)
- `class_source`, `MN48 (simpl)` and `MN48 (modif)`: `()` today, nothing after the change.
  `MN48 (simple)`: `()` before and after.
- `ru_notes`, `[пер. ИИ] слово`: `[]` today, nothing after the change. `[слово]`: `[]` before and after.
- `ru_meaning`, `сутта (SN56.11)`: `SN` today, nothing after the change. `сутта (SN 56.11)`: `SN`, and
  `birth`: all its letters, before and after.
- `ru_meaning`, `т` with the combining dot below (U+0323): the dot today, nothing after the change.
- `discourses_sutta`, `sahetu-aniccasutta`: `-` today, nothing after the change.
- `class_extra`, `extra`: nothing, before and after. `tax`: nothing today, all its letters after.
- Only after the change: `find_wrong_characters` with the rows 1 `a;`, 2 `b`, 3 `;;` and the list `a`,
  `b` returns `;` with the rows 1 and 3.
- Only after the change: `main()` with a small real database (`get_db_session` of this module replaced):
  one SBS row, one Russian row and one root with a wrong character each. The output names each of the
  three rows, and a column without a find says "ok". With 101 SBS rows, 100 are named, then "...".

## Live run
`uv run db_tests/single/sbs_test_allowable_characters.py` takes about a second and only reads. GoldenDict
and gui2 may stay open. A good result: 42 columns, 30 of them "ok". Real slips that it shows today:
- `ru_meaning_lit`: `рощe` with a Latin e (35618), `Дханањяни` with a Serbian letter (34549), other Latin
  letters in 47418, 56128, 62286, 70158 and 83335, English words in 20738.
- `ru_meaning`: `(o)` with a Latin o in 10210, 36590 and 75253, English in 83040.
- `class_example`: `ṁ` for `ṃ` in 78541.

## Not changing
- Other dashes, quotation marks and `;` `:` stand in many examples and notes, and are still reported.
  Whether they are right there is your decision: one entry in the list allows a character.
- Words like `√kar` in the meanings of grammatical terms are reported, too. There are only a few.
- The name `AllowableCharacters.ru_meaning_allowed`, which the open thread `20261116_ru-cognate` wants
  to use, stays, and still allows no Latin letters.
