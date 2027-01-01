> **Waits for:** a reply in https://github.com/digitalpalidictionary/dpd-db/issues/249 (last checked: 2027-01-01)

# Spec: Auto-bold the headword when an example is chosen

GitHub issue: https://github.com/digitalpalidictionary/dpd-db/issues/249 (upstream #249)

## Overview
In gui2, a user searches a CST book, picks an example and clicks OK. `click_choose_example_ok` cleans the text and fills the fields, and the user then bolds the headword by hand. This change bolds it in that step, in Pass1, Pass2 and DPS.

## Safety principle
Rules run in order, simple first. The first rule that finds something decides, and later rules never run. A complex rule can therefore only act where the simple ones found nothing. Bolding may only insert `<b>` and `</b>`; it never changes a letter, mark or space.

## Rules for single words
Compare without case and keep the original case.
1. **Simple:** a word-part equal to a known form, split at marks, spaces and punctuation. Sandhi spellings count: final `ṃ` as `m ñ n ṅ ṇ`, final `a i u` lengthened.
2. **Elided ending** before an apostrophe: `<b>akaṭ</b>'ānudhamme`.
3. **Form written across marks:** `<b>akkodh'ūpāyāsaṃ</b>`.
4. **Compound:** an inflected form at the end of a word-part, or the plain lemma anywhere in it; 3 letters or more, longest wins.
5. **Any known form** of 3 letters or more inside a longer word. This recovers cases rule 4 is too strict for.
6. **Stem:** a word-part starting with the lemma's stem, at most 4 letters longer than the lemma.

## Rules for idioms (lemma contains a space)
1. The whole idiom as written, using rules 1 and 3.
2. **Each word in any of its own forms**, side by side and in order: `jīvikaṃ kappeti` finds `<b>jīvikaṃ kappesi</b>`.
3. **Words apart or in another order**, all within one sentence and close together, each bolded separately: `<b>kusalañ</b>'ca <b>pucchi</b>`.
4. All words must be found. Otherwise nothing is bolded.

If no rule matches, leave the text unbolded and show "headword not found in example, bold it by hand".

## Where the known forms come from
- **Pass1/Pass2:** the current lemma, `pos`, `stem` and `pattern` fields. A stem containing `!` means lemma only, as in `InflectionsManager.process_inflection`.
- **Blank stem or pattern:** the most common pattern among headwords with the same `pos` and last 3 letters, then 2, then 1. Used only for matching, never written to the fields. This scored 95.3% identical on 4,000 headwords.
- **DPS:** the stored `inflections_list` of the loaded headword (`DpsView.headword`).
- **Idiom words:** stored forms of the headwords with that lemma. If the word is itself inflected (`muccanti`), forms of the headwords that contain it.

## Assumptions and uncertainties
- The figures come from finished examples with correct marks. Fresh CST text may do worse; Phase 6 checks this.
- The idiom rules were developed on the same 772 idioms they were scored on, so expect somewhat lower results on new ones.
- Compared with the first plan's method, 21 or 22 of the 51,302 entries get worse (prototype ties vary between runs) and about 7,300 get better.
- Idioms still missed: verb forms absent from the database (`pakkāmi`), words fused by sandhi (`aphāsum'akāsī`), and examples showing only part of the idiom.
- Your own style varies: idioms are sometimes bolded as one span, sometimes word by word.
- Every occurrence is bolded, including homonyms. SBS examples were not benchmarked.

## Constraints
- Existing functions in `example_bolding.py` keep their behaviour, because other scripts use that module.
- No database writes. No locale markers in upstream files.

## Done when
- OK fills the example with the headword bolded in Pass1, Pass2 and DPS.
- All tests pass, including the simple-case tests, unchanged since Phase 1.
- Whole-dictionary check: 0 simple cases lost, at least 95% identical, at most 1.5% unbolded.

## Not included
- A new button; bolding on Reload, Last, Swap or Arch; changing existing database rows. The upstream PR is a separate step after you are satisfied.
