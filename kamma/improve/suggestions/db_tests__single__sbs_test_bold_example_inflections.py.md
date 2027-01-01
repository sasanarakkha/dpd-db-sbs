# db_tests/single/sbs_test_bold_example_inflections.py

Version: dbae14456b
Kind: change
Summary: When you answer "y" to move a doubled first letter out of the bold word, the correction is now really saved.
Behaviour: "y" now writes the corrected example into the table sbs (until now it was lost without a message); a word that is bold several times in one example is asked once; and three more words are shown, because the last test is as strict as in upstream.
Live run: ask, writes to dpd.db (only the examples you confirm with "y") and to db_tests/single/test_bold_example_inflections.json (only words you pass with "p")
Audited by: Opus 5.6, 2026-12-31

## What it does
Goes through the examples in `sbs.discourses_example` and shows every bold word that is not an
inflection of its headword. For a doubled first letter (`<b>ddhammo</b>`) it offers to repair the text.
You start it by hand.

## Proposed changes
1. **"y" saves the correction** — the script set an attribute with the name "sbs.discourses_example" on
   the headword, which no database column belongs to, and then saved nothing. Now it sets the column of
   the SBS row. Just before it writes, it reads the example again, so that an edit which you have made
   in gui2 meanwhile is kept. At present 22 words with a doubled first letter are concerned, in the
   examples of 19 headwords.
2. **Every word is asked once** — "y" repairs all places of the word in this example, so asking again made
   no sense. In `khandha 1` (23437), `<b>kkhandho</b>` was asked five times.
3. **The last test compares the whole word**, as upstream does since this year. Until now only the
   beginning had to agree, so three wrong words were not shown: `uddharitvā` (15209), `ññū` (28968),
   `samaṇabrāhmaṇiyā` (59215).
4. **The database is loaded when the script starts, not when it is imported** — without this the
   functions cannot be tested.
5. **Dead code** — `check_username` and `get_headword`, which nothing calls. Type hints.

## Checks before applying
- `git grep -n -w --untracked -e 'check_username' -- ':!kamma/archive' ':!kamma/threads' ':!kamma/improve/suggestions' ':!kamma/improve/log.md' ':!kamma/improve/ideas.md'`
  finds only this script.
- `git grep -n -w --untracked -e 'get_headword' -- db_tests` finds, besides this script, only
  `db_tests/single/test_bold_example_inflections.py`, which has a method of its own with this name.

## Tests
`tests/db_tests/test_sbs_test_bold_example_inflections.py` (new; add it to fork_checks.yml). The
functions need no real `GlobalVars`: a `SimpleNamespace` with the attributes they use is enough.
- `find_all_bold_words`, field `sbs.discourses_example`: finds both bold words of the example; no SBS
  row, or an empty example: no words. Same before and after.
- `test7`, second pass, bold word `<b>ddhammo</b>`, answer "y": the session is saved once. Today
  `sbs.discourses_example` stays as it is; after the change it is `d<b>dhammo</b>`.
- `test7`, second pass, answer "n": the example stays as it is. Same before and after.
- After the change only: `test7`, answer "y", while a second connection to the same database file has
  added a word to the example: the database has both, the added word and the correction.
- After the change only: an example with the same bold word twice: `find_all_bold_words` finds it once.
- `test8`, inflection `dhamma`: `dhammā` is accepted, before and after. `dhammasaṅgahā` is accepted
  today; after the change it is shown.

## Live run
`uv run python db_tests/single/sbs_test_bold_example_inflections.py`. It asks at every word, so the
owner runs it. "x" ends it. GoldenDict and gui2 may stay open. But open a word in gui2 only after you
have answered its question here: a DPS tab that was open before writes its old text back.

## Not changing
- `print` from `rich`: the questions stand on one line with their answer, which `pr` cannot do, and
  upstream does the same.
- The two counters count differently from upstream, but only the number on the screen depends on it.
