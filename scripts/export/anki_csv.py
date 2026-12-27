#!/usr/bin/env python3

"""
Export db into csv for various anki decks
- dhp
- sbs ped
- parittas
- dps
- pali classes
- suttas
- roots and phonetic changes for pali class
- vibhanga for bhikkhu patimokkha

"""

import csv
import datetime
import os
import re
from difflib import SequenceMatcher

from sqlalchemy import func
from sqlalchemy.orm import joinedload

from db.db_helpers import get_db_session
from db.models import SBS, DpdHeadword, DpdRoot
from tools.clean_machine import clean_machine
from tools.pali_sort_key import pali_sort_key
from tools.paths import ProjectPaths
from tools.paths_dps import DPSPaths
from tools.printer import printer as pr
from tools.sbs_table_functions import SBS_table_tools, paragraphs_are_similar_sbs

current_date = datetime.datetime.now(datetime.UTC).date().strftime("%m-%d")
current_date_year = datetime.datetime.now(datetime.UTC).date().strftime("%y-%m-%d")

sbs_ped_link = 'Spot a mistake? <a class="link" href="https://docs.google.com/forms/d/e/1FAIpQLScNC5v2gQbBCM3giXfYIib9zrp-WMzwJuf_iVXEMX2re4BFFw/viewform?usp=pp_url&entry.438735500'

dps_link = 'Нашли ошибку? <a class="link" href="https://docs.google.com/forms/d/1iMD9sCSWFfJAFCFYuG9HRIyrr9KFRy0nAOVApM998wM/viewform?usp=pp_url&entry.438735500'


def get_common_root_examples(root_example: str, main_verb: str) -> str:
    """Get comma-separated root examples, excluding the main verb."""
    examples = [example.strip() for example in root_example.split(",")]
    examples = [example for example in examples if example and example != main_verb]
    return ", ".join(examples)


_FOLD_TABLE = str.maketrans("āīūṭḍṇḷṃñṅ", "aiutdnlmnn")


NOUN_POS = ("masc", "fem", "nt")
# nouns, plus adjectives and participles that work as nouns/adjectives;
# actual verbs (pr, aor, fut, perf, imperf, ...) are never used
EXAMPLE_POS = (*NOUN_POS, "adj", "pp", "ptp")
# verbal forms, only used as a fallback when a root has no other examples
FALLBACK_POS = (*EXAMPLE_POS, "abs", "ger", "prp")
EXAMPLE_MIN_EBT_COUNT = 5
FALLBACK_MIN_EBT_COUNT = 1


def _lemmas_are_similar(a: str, b: str, min_shared: int = 4) -> bool:
    """True if two lemmas look like variants of one word, ignoring vowel length
    and diacritics (pāda ~ pada, sugata ~ sugati). Similar when:
    - one is a prefix of the other (vega ~ vegena, vāda ~ vādī)
    - they share min_shared letters in a row
    - they share 3 letters in a row and start with the same 3 letters"""
    a = a.translate(_FOLD_TABLE)
    b = b.translate(_FOLD_TABLE)
    if a.startswith(b) or b.startswith(a):
        return True
    shortest = min(len(a), len(b))
    longest = SequenceMatcher(None, a, b).find_longest_match(0, len(a), 0, len(b))
    if longest.size >= min(min_shared, shortest):
        return True
    return longest.size >= 3 and a[:3] == b[:3]


def pick_distinct_lemmas(
    lemmas: list[str], picked: list[str] | None = None, limit: int = 3
) -> list[str]:
    """Add lemmas in the given order to `picked` (up to `limit` in total),
    skipping any lemma similar to one already picked."""
    picked = list(picked) if picked else []
    for lemma in lemmas:
        if len(picked) >= limit:
            break
        if any(_lemmas_are_similar(lemma, p) for p in picked):
            continue
        picked.append(lemma)
    return picked


def _example_tier(i: DpdHeadword) -> int:
    """Preference tier, lower is better:
    0 noun, no prefix / 1 noun, prefixed / 2 adj, pp, ptp, no prefix / 3 same, prefixed."""
    return (0 if i.pos in NOUN_POS else 2) + (1 if " " in i.family_root else 0)


def _pick_by_example_stages(ranked: list[DpdHeadword]) -> list[str]:
    """Pick up to 3 distinct lemmas from `ranked`, in stages:
    1. words with example_1 and example_2
    2. if 1 or fewer picked: words with example_1 or example_2
    3. if none picked: words without examples
    """
    both = [x.lemma_clean for x in ranked if x.example_1 and x.example_2]
    picked = pick_distinct_lemmas(both)
    if len(picked) <= 1:
        one = [x.lemma_clean for x in ranked if x.example_1 or x.example_2]
        picked = pick_distinct_lemmas(one, picked)
    if not picked:
        picked = pick_distinct_lemmas([x.lemma_clean for x in ranked])
    return picked


def pick_root_examples(candidates: list[DpdHeadword], main_verb: str) -> list[str]:
    """Pick up to 3 distinct example lemmas for a root, never the main_verb,
    a pos "root" entry or a "(gram)" meaning.

    `candidates` must be ordered by ebt_count desc. Each round ranks words by
    _example_tier, then ebt_count, and runs _pick_by_example_stages. Later
    rounds only run if every earlier round found nothing:
    1. EXAMPLE_POS, ebt_count >= 5, no passive/causative
    2. EXAMPLE_POS, ebt_count >= 1, no passive/causative
    3. FALLBACK_POS (adds abs, ger, prp), ebt_count >= 5, no passive/causative
    4. FALLBACK_POS, ebt_count >= 5, passive/causative allowed
    5. any part of speech (actual verbs too), ebt_count >= 5, passive/causative allowed
    """
    rounds: tuple[tuple[tuple[str, ...] | None, int, bool], ...] = (
        (EXAMPLE_POS, EXAMPLE_MIN_EBT_COUNT, False),
        (EXAMPLE_POS, FALLBACK_MIN_EBT_COUNT, False),
        (FALLBACK_POS, EXAMPLE_MIN_EBT_COUNT, False),
        (FALLBACK_POS, EXAMPLE_MIN_EBT_COUNT, True),
        (None, EXAMPLE_MIN_EBT_COUNT, True),
    )
    for pos_list, min_ebt, allow_pass_caus in rounds:
        pool = [
            x
            for x in candidates
            if x.lemma_clean != main_verb
            and x.pos != "root"
            and "(gram)" not in x.meaning_1
            and (pos_list is None or x.pos in pos_list)
            and x.ebt_count >= min_ebt
            and (
                allow_pass_caus or ("pass" not in x.grammar and "caus" not in x.grammar)
            )
        ]
        ranked = sorted(pool, key=_example_tier)  # stable: keeps ebt_count order
        picked = _pick_by_example_stages(ranked)
        if picked:
            return picked
    return []


def common_roots(db_session, dpspth):
    """
    Export the most common roots (with at least 50 words) and their most frequent words to a CSV.
    """
    pr.yellow_title("Exporting most common roots to CSV")

    # Subquery: count headwords per root
    root_counts = (
        db_session.query(
            DpdHeadword.root_key.label("root"),
            func.count(DpdHeadword.id).label("root_count"),
        )
        .group_by(DpdHeadword.root_key)
        .subquery()
    )

    # Join DpdRoot with the subquery and filter
    roots_db = (
        db_session.query(DpdRoot, root_counts.c.root_count)
        .join(root_counts, DpdRoot.root == root_counts.c.root)
        .filter(DpdRoot.root_has_verb == "･")
        .filter(DpdRoot.root_example != "")
        # .filter(root_counts.c.root_count >= 20)
        .order_by(root_counts.c.root_count.desc())
        # .limit(400)
        .all()
    )

    columns_names = [
        "root",
        "root_clean",
        "sanskrit_root",
        "root_group",
        "root_sign",
        "root_meaning",
        "main_verb",
        "examples",
        "native",
        "test",
        "feedback",
    ]

    # One query for all rooted headwords (no index on root_key, so a query per
    # root would scan the whole table each time), grouped by root, ebt_count desc
    headwords_by_root: dict[str, list[DpdHeadword]] = {}
    for headword in (
        db_session.query(DpdHeadword)
        .filter(DpdHeadword.root_key != "")
        .filter(~DpdHeadword.stem.contains("!"))
        .order_by(DpdHeadword.ebt_count.desc())
        .all()
    ):
        headwords_by_root.setdefault(headword.root_key, []).append(headword)

    rows = []
    ru_rows = []
    for root_obj, _ in roots_db:
        root = root_obj.root

        root_headwords = headwords_by_root.get(root, [])

        # --- Find main_verb ---
        main_verb_obj = next(
            (
                x
                for x in root_headwords
                if x.pos == "pr"
                and "pass" not in x.grammar
                and "caus" not in x.grammar
                and " " not in x.family_root
            ),
            None,
        )
        main_verb = main_verb_obj.lemma_clean if main_verb_obj else ""

        examples_objs = [x for x in root_headwords if x.meaning_1 != ""]
        examples = ", ".join(pick_root_examples(examples_objs, main_verb))

        root_clean = re.sub(r" \d*$", "", str(root))
        feedback = f"""{sbs_ped_link}={root_clean}&entry.1433863141=common-roots-{current_date_year}">Fix it here.</a>"""

        row = [
            root_obj.root,
            root_obj.root_clean,
            root_obj.sanskrit_root,
            root_obj.root_group,
            root_obj.root_sign,
            root_obj.root_meaning,
            main_verb,
            examples,
            "",
            current_date,
            feedback,
        ]
        rows.append([x if x is not None else "" for x in row])

        ru_row = [root_obj.root, root_obj.root_ru_meaning]
        ru_rows.append([x if x is not None else "" for x in ru_row])

    output_path = os.path.join(dpspth.anki_csvs_dir, "pali_class", "common_roots.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(
            [
                "root",
                "root_clean",
                "sanskrit_root",
                "root_group",
                "root_sign",
                "root_meaning",
                "main_verb",
                "examples",
                "native",
                "test",
                "feedback",
            ]
        )
        writer.writerows(rows)

    # Save the list of field names to a text file
    if dpspth.sbs_anki_style_dir.exists():
        pr.green("Saving field list to sbs directory.")
        field_list_path = dpspth.sbs_anki_style_dir / "field-list-common-roots.md"
        with open(field_list_path, "w", encoding="utf-8") as file:
            columns_with_marks = columns_names + ["marks"]
            file.write("# Field List: Common Roots\n\n```\n")
            file.write("\n".join(columns_with_marks))
            file.write("\n```\n")
    else:
        pr.red("sbs_anki_style_dir not found")

    pr.green(f"{len(rows)} roots saved to common_roots.csv")

    # Save ru_common_roots to csv file
    ru_output_path = os.path.join(
        dpspth.anki_csvs_dir, "pali_class", "ru_common_roots.csv"
    )
    with open(ru_output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(
            [
                "root",
                "root_clean",
                "sanskrit_root",
                "root_group",
                "root_sign",
                "root_meaning",
                "main_verb",
                "examples",
                "native",
                "feedback",
            ]
        )
        writer.writerows(ru_rows)
    pr.green(f"{len(ru_rows)} Russian root meanings saved to ru_common_roots.csv")


def join(*args):
    """Join elements of a list with a specified separator."""
    return " ".join(
        filter(None, [arg.replace(" ", "-") if arg else None for arg in args])
    )


def none_to_empty(values: list) -> list:
    """Replace None with empty string."""
    return ["" if x is None else x for x in values]


def get_feedback(i: DpdHeadword, deck_name):
    """Get the feedback link for a given deck."""
    if deck_name == "dps":
        return f"""{dps_link}={i.lemma_1}&entry.1433863141={deck_name.upper()}-{current_date_year}">Пожалуйста сообщите.</a>"""
    else:
        return f"""{sbs_ped_link}={i.lemma_1}&entry.1433863141={deck_name.upper()}-{current_date_year}">Fix it here.</a>"""


def get_root_info(i: DpdHeadword):
    """Get all root data with keys from a DpdHeadword object."""
    root_key = re.sub(r" \d*$", "", i.root_key) if i.rt is not None else None

    return [
        i.rt.sanskrit_root if i.rt is not None else None,
        i.rt.sanskrit_root_meaning if i.rt is not None else None,
        i.rt.sanskrit_root_class if i.rt is not None else None,
        root_key,
        i.rt.root_has_verb if i.rt is not None else None,
        i.rt.root_group if i.rt is not None else None,
        i.root_sign if i.rt is not None else None,
        i.rt.root_meaning if i.rt is not None else None,
        i.root_base if i.rt is not None else None,
    ]


def get_grammar_and_meaning(i: DpdHeadword):
    """Get all grammar data with meanings from a DpdHeadword object."""
    grammar_and_meaning = [
        i.grammar,
        i.neg,
        i.verb,
        i.trans,
        i.plus_case,
        i.meaning_1 if i.meaning_1 else i.meaning_2,
        i.meaning_lit,
    ]

    return grammar_and_meaning


def get_construction(i):
    """Get all construction data from a DpdHeadword object."""
    construction = [
        i.construction.replace("\n", "<br>") if i.construction else None,
        i.derivative,
        i.suffix,
        i.phonetic.replace("\n", "<br>") if i.phonetic else None,
        i.compound_type,
        i.compound_construction,
    ]

    return construction


def get_sbs_info(i: DpdHeadword):
    """Get all SBS related data from a DpdHeadword object."""
    sbs_info = [
        i.sbs.sbs_source_1.replace("\n", "<br>") if i.sbs.sbs_chapter_1 else None,
        i.sbs.sbs_sutta_1.replace("\n", "<br>") if i.sbs.sbs_chapter_1 else None,
        i.sbs.sbs_example_1.replace("\n", "<br>") if i.sbs.sbs_chapter_1 else None,
        i.sbs.sbs_chant_pali_1 if i.sbs else None,
        i.sbs.sbs_chant_eng_1 if i.sbs else None,
        i.sbs.sbs_chapter_1 if i.sbs else None,
        i.sbs.sbs_source_2.replace("\n", "<br>") if i.sbs.sbs_chapter_2 else None,
        i.sbs.sbs_sutta_2.replace("\n", "<br>") if i.sbs.sbs_chapter_2 else None,
        i.sbs.sbs_example_2.replace("\n", "<br>") if i.sbs.sbs_chapter_2 else None,
        i.sbs.sbs_chant_pali_2 if i.sbs else None,
        i.sbs.sbs_chant_eng_2 if i.sbs else None,
        i.sbs.sbs_chapter_2 if i.sbs else None,
        i.antonym,
        i.synonym,
        i.variant,
        i.commentary.replace("\n", "<br>") if i.commentary else None,
        i.notes.replace("\n", "<br>") if i.notes else None,
    ]

    return sbs_info


def get_paritta_source(i: DpdHeadword, chant_names: list[str]):
    """Get Paritta source info from SBS info in a DpdHeadword object."""
    sbs_sources = [i.sbs.sbs_source_1, i.sbs.sbs_source_2]
    sbs_suttas = [i.sbs.sbs_sutta_1, i.sbs.sbs_sutta_2]
    sbs_examples = [i.sbs.sbs_example_1, i.sbs.sbs_example_2]
    sbs_palichants = [i.sbs.sbs_chant_pali_1, i.sbs.sbs_chant_pali_2]

    for source, sutta, example, palichant in zip(
        sbs_sources, sbs_suttas, sbs_examples, sbs_palichants
    ):
        if any(chant_name in palichant for chant_name in chant_names):
            return (
                source.replace("\n", "<br>") if source else None,
                sutta.replace("\n", "<br>") if sutta else None,
                example.replace("\n", "<br>") if example else None,
            )

    return None, None, None


def get_example_for_class(sbs: SBS, i: DpdHeadword):
    """Gets the first available (source, sutta, example) set based on priority."""

    sources_priority = [
        ("class_source", "class_sutta", "class_example"),
        ("sbs_source_1", "sbs_sutta_1", "sbs_example_1"),
        ("sbs_source_2", "sbs_sutta_2", "sbs_example_2"),
        ("dhp_source", "dhp_sutta", "dhp_example"),
        ("pat_source", "pat_sutta", "pat_example"),
        ("vib_source", "vib_sutta", "vib_example"),
        ("discourses_source", "discourses_sutta", "discourses_example"),
    ]

    for src_attr, sut_attr, ex_attr in sources_priority:
        example_val = getattr(sbs, ex_attr, None)
        if example_val:  # Prioritize if example field is non-empty
            source_val = getattr(sbs, src_attr, None)
            sutta_val = getattr(sbs, sut_attr, None)
            return (
                source_val.replace("\n", "<br>") if source_val else None,
                sutta_val.replace("\n", "<br>") if sutta_val else None,
                example_val.replace("\n", "<br>") if example_val else None,
            )
    if i.source_1:
        return i.source_1, i.sutta_1, i.example_1
    elif i.source_2:
        return i.source_2, i.sutta_2, i.example_2
    else:
        return None, None, None


def get_unique_example_2(sbs: SBS | None):
    """
    Checks i.sbs.class_example against other example fields for similarity (factor 0.7).
    Returns the source, sutta, and example of the first unique instance found
    in the priority list.
    """
    if not sbs:
        return None, None, None

    class_example_cleaned = clean_machine(sbs.class_example)

    other_examples_attrs = [
        ("sbs_source_1", "sbs_sutta_1", "sbs_example_1"),
        ("sbs_source_2", "sbs_sutta_2", "sbs_example_2"),
        ("dhp_source", "dhp_sutta", "dhp_example"),
        ("pat_source", "pat_sutta", "pat_example"),
        ("vib_source", "vib_sutta", "vib_example"),
        ("discourses_source", "discourses_sutta", "discourses_example"),
    ]

    for src_attr, sut_attr, ex_attr in other_examples_attrs:
        current_source = getattr(sbs, src_attr, None)
        current_sutta = getattr(sbs, sut_attr, None)
        current_example = getattr(sbs, ex_attr, None)
        if current_example:
            current_example_cleaned = clean_machine(current_example)

            if (
                current_example_cleaned
                and class_example_cleaned
                and not paragraphs_are_similar_sbs(
                    class_example_cleaned, current_example_cleaned, 0.7
                )
            ):
                if (
                    class_example_cleaned in current_example_cleaned
                    or current_example_cleaned in class_example_cleaned
                ):
                    continue
                return (
                    current_source.replace("\n", "<br>") if current_source else None,
                    current_sutta.replace("\n", "<br>") if current_sutta else None,
                    current_example.replace("\n", "<br>") if current_example else None,
                )

    return None, None, None


def dhp(dpspth, dpd_db):
    """Returns a list of rows for dhp csv."""
    pr.yellow_title("making dhp csv")

    def _is_needed(i: DpdHeadword) -> bool:
        return bool(i.sbs and i.sbs.dhp_source)

    columns_names = [
        "id",
        "pali",
        "grammar",
        "neg",
        "verb",
        "trans",
        "plus_case",
        "meaning",
        "meaning_lit",
        "native",
        "sanskrit",
        "sanskrit_root",
        "sanskrit_root_meaning",
        "sanskrit_root_class",
        "root",
        "root_has_verb",
        "root_group",
        "root_sign",
        "root_meaning",
        "root_base",
        "construction",
        "derivative",
        "suffix",
        "phonetic",
        "compound_type",
        "compound_construction",
        "source",
        "sutta",
        "example",
        "translation",
        "link",
        "audio",
        "test",
        "feedback",
        "marks",
    ]

    def dhp_row(i: DpdHeadword) -> list[str]:
        fields = [
            i.id,
            i.lemma_1,
            *get_grammar_and_meaning(i),
            "",
            i.sanskrit,
            *get_root_info(i),
            *get_construction(i),
            i.sbs.dhp_source.replace("\n", "<br>") if i.sbs else None,
            i.sbs.dhp_sutta.replace("\n", "<br>") if i.sbs else None,
            i.sbs.dhp_example.replace("\n", "<br>") if i.sbs else None,
            SBS_table_tools().get_dhp_translation(i.sbs.dhp_source) if i.sbs else "",
            i.link.replace("\n", "<br>") if i.link else None,
            SBS_table_tools().generate_sbs_audio(i.lemma_clean),
            current_date,
            get_feedback(i, "dhp"),
        ]

        return none_to_empty(fields)

    rows = (dhp_row(i) for i in dpd_db if _is_needed(i))
    rows_list = list(rows)
    # Sort rows based on source
    sorted_rows = sorted(rows_list, key=lambda x: int(re.findall(r"\d+", x[26])[0]))

    # Save anki_dhp to csv file
    output_path = os.path.join(dpspth.anki_csvs_dir, "anki_dhp.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(sorted_rows)
    pr.green(f"{len(sorted_rows)} rows has been saved to csv")

    # Save the list of field names to a text file
    if dpspth.sbs_anki_style_dir.exists():
        pr.green("Saving field list to sbs directory.")
        field_list_path = dpspth.sbs_anki_style_dir / "field-list-dhp.md"
        with open(field_list_path, "w", encoding="utf-8") as file:
            file.write("# Field List: Dhp\n\n```\n")
            file.write("\n".join(columns_names))
            file.write("\n```\n")
    else:
        pr.red("sbs_anki_style_dir not found")


def sbs_per(dpspth, dpd_db):
    """Returns a list of rows for sbs_per csv."""
    pr.yellow_title("making sbs per csv")

    def _is_needed(i: DpdHeadword):
        return bool(i.sbs and i.sbs.sbs_index)

    columns_names = [
        "id",
        "pali",
        "grammar",
        "neg",
        "verb",
        "trans",
        "plus_case",
        "meaning",
        "meaning_lit",
        "native",
        "sbs_meaning",
        "sanskrit",
        "sanskrit_root",
        "sanskrit_root_meaning",
        "sanskrit_root_class",
        "root",
        "root_has_verb",
        "root_group",
        "root_sign",
        "root_meaning",
        "root_base",
        "construction",
        "derivative",
        "suffix",
        "phonetic",
        "compound_type",
        "compound_construction",
        "sbs_source_1",
        "sbs_sutta_1",
        "sbs_example_1",
        "sbs_chant_pali_1",
        "sbs_chant_eng_1",
        "sbs_chapter_1",
        "sbs_source_2",
        "sbs_sutta_2",
        "sbs_example_2",
        "sbs_chant_pali_2",
        "sbs_chant_eng_2",
        "sbs_chapter_2",
        "antonym",
        "synonym",
        "variant",
        "commentary",
        "notes",
        "sbs_notes",
        "link",
        "sbs_index",
        "audio",
        "test",
        "feedback",
        "marks",
    ]

    def sbs_row(i: DpdHeadword) -> list[str]:
        tags = join(
            i.sbs.sbs_chant_pali_1,
            i.sbs.sbs_chant_pali_2,
        )

        fields = [
            i.id,
            i.lemma_1,
            *get_grammar_and_meaning(i),
            "",
            i.sbs.sbs_meaning if i.sbs else None,
            i.sanskrit,
            *get_root_info(i),
            *get_construction(i),
            *get_sbs_info(i),
            i.sbs.sbs_notes.replace("\n", "<br>") if i.sbs else None,
            i.link.replace("\n", "<br>") if i.link else None,
            i.sbs.sbs_index if i.sbs else None,
            SBS_table_tools().generate_sbs_audio(i.lemma_clean),
            current_date,
            get_feedback(i, "sbs"),
            tags,
        ]

        return none_to_empty(fields)

    rows = (sbs_row(i) for i in dpd_db if _is_needed(i))
    rows_list = list(rows)

    # Save anki_sbs to csv file
    output_path = os.path.join(dpspth.anki_csvs_dir, "anki_sbs.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(rows_list)
    pr.green(f"{len(rows_list)} rows has been saved to csv")

    # Save the list of field names to a text file
    if dpspth.sbs_anki_style_dir.exists():
        pr.green("Saving field list to sbs directory.")
        field_list_path = dpspth.sbs_anki_style_dir / "field-list-sbs.md"
        with open(field_list_path, "w", encoding="utf-8") as file:
            file.write("# Field List: SBS Vocab\n\n```\n")
            file.write("\n".join(columns_names))
            file.write("\n```\n")
    else:
        pr.red("sbs_anki_style_dir not found")


def parittas(dpspth, dpd_db):
    """Returns a list of rows for parittas csv."""
    pr.yellow_title("making parittas csv")

    chant_names = ["Karaṇīya-metta-sutta", "Ratana-sutta", "Maṅgala-sutta"]

    def _is_needed(i: DpdHeadword):
        if i.sbs:
            sources = [
                i.sbs.sbs_chant_pali_1,
                i.sbs.sbs_chant_pali_2,
            ]
            return any(
                chant_name in source for source in sources for chant_name in chant_names
            )

    columns_names = [
        "id",
        "pali",
        "grammar",
        "meaning",
        "meaning_lit",
        "root",
        "root_group",
        "root_sign",
        "root_meaning",
        "root_base",
        "construction",
        "source",
        "sutta",
        "example",
        "audio",
        "test",
        "feedback",
        "marks",
    ]

    def parittas_row(i: DpdHeadword, chant_names) -> list[str]:
        root_key = re.sub(r" \d*$", "", i.root_key) if i.rt is not None else None
        fields = [
            i.id,
            i.lemma_1,
            i.grammar,
            i.meaning_1 if i.meaning_1 else i.meaning_2,
            i.meaning_lit,
            root_key,
            i.rt.root_group if i.rt is not None else None,
            i.root_sign if i.rt is not None else None,
            i.rt.root_meaning if i.rt is not None else None,
            i.root_base if i.rt is not None else None,
            i.construction.replace("\n", "<br>") if i.construction else None,
            *get_paritta_source(i, chant_names),
            SBS_table_tools().generate_sbs_audio(i.lemma_clean),
            current_date,
            get_feedback(i, "paritta"),
        ]

        return none_to_empty(fields)

    rows = (parittas_row(i, chant_names) for i in dpd_db if _is_needed(i))
    rows_list = list(rows)
    # Sort rows based on source
    sorted_rows = sorted(rows_list, key=lambda x: x[11])

    # Save anki_sbs to csv file
    output_path = os.path.join(dpspth.anki_csvs_dir, "anki_parittas.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(sorted_rows)
    pr.green(f"{len(sorted_rows)} rows has been saved to csv")

    # Save the list of field names to a text file
    if dpspth.sbs_anki_style_dir.exists():
        pr.green("Saving field list to sbs directory.")
        field_list_path = dpspth.sbs_anki_style_dir / "field-list-parittas.md"
        with open(field_list_path, "w", encoding="utf-8") as file:
            file.write("# Field List: Parittas\n\n```\n")
            file.write("\n".join(columns_names))
            file.write("\n```\n")
    else:
        pr.red("sbs_anki_style_dir not found")


def dps(dpspth, dpd_db):
    """Returns a list of rows for dps csv."""
    pr.yellow_title("making dps csv")

    def _is_needed(i: DpdHeadword):
        return bool(
            i.sbs
            and (
                i.sbs.class_anki
                or i.sbs.discourses_example
                or i.sbs.vib_example
                or i.sbs.pat_example
                or i.sbs.sbs_index
            )
        )

    columns_names = [
        "id",
        "pali",
        "grammar",
        "neg",
        "verb",
        "trans",
        "plus_case",
        "meaning",
        "meaning_lit",
        "ru_meaning",
        "ru_meaning_lit",
        "sbs_meaning",
        "sanskrit",
        "sanskrit_root",
        "sanskrit_root_meaning",
        "sanskrit_root_ru_meaning",
        "sanskrit_root_class",
        "root",
        "root_has_verb",
        "root_group",
        "root_sign",
        "root_meaning",
        "root_ru_meaning",
        "root_base",
        "construction",
        "derivative",
        "suffix",
        "phonetic",
        "compound_type",
        "compound_construction",
        "source_1",
        "sutta_1",
        "example_1",
        "source_2",
        "sutta_2",
        "example_2",
        "antonym",
        "synonym",
        "variant",
        "commentary",
        "notes",
        "sbs_notes",
        "ru_notes",
        "link",
        "audio",
        "test",
        "feedback",
        "marks",
    ]

    def dps_row(i: DpdHeadword) -> list[str]:
        # all three from one place, so an example never gets another one's source
        if i.example_1:
            example_set = (i.source_1, i.sutta_1, i.example_1)
        else:
            example_set = get_example_for_class(i.sbs, i)
        source, sutta, example = (
            value.replace("\n", "<br>") if value else None for value in example_set
        )

        root_key = re.sub(r" \d*$", "", i.root_key) if i.rt is not None else None

        fields = [
            i.id,
            i.lemma_1,
            *get_grammar_and_meaning(i),
            i.ru.ru_meaning if i.ru else None,
            i.ru.ru_meaning_lit if i.ru else None,
            i.sbs.sbs_meaning if i.sbs else None,
            i.sanskrit,
            i.rt.sanskrit_root if i.rt is not None else None,
            i.rt.sanskrit_root_meaning if i.rt is not None else None,
            i.rt.sanskrit_root_ru_meaning if i.rt is not None else None,
            i.rt.sanskrit_root_class if i.rt is not None else None,
            root_key if i.rt is not None else None,
            i.rt.root_has_verb if i.rt is not None else None,
            i.rt.root_group if i.rt is not None else None,
            i.root_sign if i.rt is not None else None,
            i.rt.root_meaning if i.rt is not None else None,
            i.rt.root_ru_meaning if i.rt is not None else None,
            i.root_base if i.rt is not None else None,
            *get_construction(i),
            source,
            sutta,
            example,
            i.source_2.replace("\n", "<br>") if i.source_2 else None,
            i.sutta_2.replace("\n", "<br>") if i.sutta_2 else None,
            i.example_2.replace("\n", "<br>") if i.example_2 else None,
            i.antonym,
            i.synonym,
            i.variant,
            i.commentary.replace("\n", "<br>") if i.commentary else None,
            i.notes.replace("\n", "<br>") if i.notes else None,
            i.sbs.sbs_notes.replace("\n", "<br>") if i.sbs else None,
            i.ru.ru_notes.replace("\n", "<br>") if i.ru else None,
            i.link.replace("\n", "<br>") if i.link else None,
            SBS_table_tools().generate_sbs_audio(i.lemma_clean),
            current_date,
            get_feedback(i, "dps"),
        ]

        return none_to_empty(fields)

    rows = (dps_row(i) for i in dpd_db if _is_needed(i))
    rows_list = list(rows)

    # Save anki_sbs to csv file
    output_path = os.path.join(dpspth.anki_csvs_dir, "anki_dps.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(rows_list)
    pr.green(f"{len(rows_list)} rows has been saved to csv")

    # Save the list of field names to a text file
    if dpspth.sbs_anki_style_dir.exists():
        pr.green("Saving field list to sbs directory.")
        field_list_path = dpspth.sbs_anki_style_dir / "field-list-dps.md"
        with open(field_list_path, "w", encoding="utf-8") as file:
            file.write("# Field List: Dps\n\n```\n")
            file.write("\n".join(columns_names))
            file.write("\n```\n")
    else:
        pr.red("sbs_anki_style_dir not found")


def classes(dpspth, dpd_db, unique_sbs_class_values):
    """Returns a list of rows for classes csvs."""
    pr.yellow_title("making classes csv")

    # Ensure the output directory exists
    output_dir = os.path.join(dpspth.anki_csvs_dir, "pali_class", "classes")
    os.makedirs(output_dir, exist_ok=True)

    def _is_needed(i: DpdHeadword):
        return bool(i.sbs and i.sbs.class_anki)

    columns_names = [
        "id",
        "pali",
        "class_anki",
        "grammar",
        "neg",
        "verb",
        "trans",
        "plus_case",
        "meaning",
        "meaning_lit",
        "native",
        "sanskrit",
        "sanskrit_root",
        "sanskrit_root_meaning",
        "sanskrit_root_class",
        "root",
        "root_has_verb",
        "root_group",
        "root_sign",
        "root_meaning",
        "root_base",
        "construction",
        "derivative",
        "suffix",
        "phonetic",
        "compound_type",
        "compound_construction",
        "source",
        "sutta",
        "example",
        "translation",
        "extra",
        "antonym",
        "synonym",
        "variant",
        "commentary",
        "notes",
        "sbs_notes",
        "link",
        "audio",
        "test",
        "feedback",
        "marks",
    ]

    def classes_row(i: DpdHeadword) -> list[str]:
        source, sutta, example = get_example_for_class(i.sbs, i)

        fields = [
            i.id,
            i.lemma_1,
            i.sbs.class_anki if i.sbs else None,
            *get_grammar_and_meaning(i),
            "",
            i.sanskrit,
            *get_root_info(i),
            *get_construction(i),
            source,
            sutta,
            example,
            i.sbs.class_example_translation if i.sbs else None,
            i.sbs.class_extra if i.sbs else None,
            i.antonym,
            i.synonym,
            i.variant,
            i.commentary.replace("\n", "<br>") if i.commentary else None,
            i.notes.replace("\n", "<br>") if i.notes else None,
            i.sbs.sbs_notes.replace("\n", "<br>")
            if i.sbs and i.sbs.sbs_notes
            else None,
            i.link.replace("\n", "<br>") if i.link else None,
            SBS_table_tools().generate_sbs_audio(i.lemma_clean),
            current_date,
            get_feedback(i, "class"),
        ]

        return none_to_empty(fields)

    # Save clases one by one to csvs
    for sbs_class_value in unique_sbs_class_values:
        output_path = os.path.join(
            dpspth.anki_csvs_dir,
            "pali_class",
            "classes",
            f"class_{sbs_class_value}.csv",
        )
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, delimiter="\t")
            writer.writerows(
                classes_row(i)
                for i in dpd_db
                if _is_needed(i) and i.sbs.class_anki == sbs_class_value
            )
    # Save all basic classes to csv
    all_sbs_class_values = [
        value for value in unique_sbs_class_values if 1 <= value <= 29
    ]
    all_classes = []
    for sbs_class_value in all_sbs_class_values:
        rows = (
            classes_row(i)
            for i in dpd_db
            if _is_needed(i) and i.sbs.class_anki == sbs_class_value
        )
        all_classes += rows
    all_classes_list = list(all_classes)
    output_path = os.path.join(dpspth.anki_csvs_dir, "pali_class", "class_all.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(all_classes_list)
    pr.green(f"{len(all_classes_list)} rows has been saved to class_all.csv")

    # Save ru for all basic classes to csv
    def ru_classes_row(i: DpdHeadword) -> list[str]:
        fields = [
            i.id,
        ]

        if i.ru.ru_meaning_lit:
            ru_meaning = i.ru.ru_meaning + "; досл. " + i.ru.ru_meaning_lit
        else:
            ru_meaning = i.ru.ru_meaning
        fields.append(ru_meaning)

        return none_to_empty(fields)

    ru_all_classes = []
    for sbs_class_value in all_sbs_class_values:
        rows = (
            ru_classes_row(i)
            for i in dpd_db
            if _is_needed(i) and i.sbs.class_anki == sbs_class_value and i.ru
        )
        ru_all_classes += rows
    ru_all_classes_list = list(ru_all_classes)
    output_path = os.path.join(dpspth.anki_csvs_dir, "pali_class", "class_ru.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(ru_all_classes_list)

    # Save all classes including upcoming
    rows_total = (classes_row(i) for i in dpd_db if _is_needed(i))
    rows_total_list = list(rows_total)
    output_path = os.path.join(output_dir, "class_total.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(rows_total_list)

    # Save class_upcoming to a CSV file
    all_classes_set = {tuple(row) for row in all_classes_list}
    rows_upcoming = [
        row for row in rows_total_list if tuple(row) not in all_classes_set
    ]
    output_path = os.path.join(output_dir, "class_upcoming.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(rows_upcoming)

    # Save the list of field names to a text file
    if dpspth.sbs_anki_style_dir.exists():
        pr.green("Saving field list to sbs directory.")
        field_list_path = dpspth.sbs_anki_style_dir / "field-list-vocab-class.md"
        with open(field_list_path, "w", encoding="utf-8") as file:
            file.write("# Field List: Vocab Class\n\n```\n")
            file.write("\n".join(columns_names))
            file.write("\n```\n")
    else:
        pr.red("sbs_anki_style_dir not found")


def suttas(dpspth, dpd_db):
    """Returns a list of rows for suttas csv."""
    pr.yellow_title("making suttas csv")

    def _is_needed(i: DpdHeadword):
        return bool(i.sbs and i.sbs.discourses_example)

    columns_names = [
        "id",
        "pali",
        "grammar",
        "neg",
        "verb",
        "trans",
        "plus_case",
        "meaning",
        "meaning_lit",
        "native",
        "sanskrit",
        "sanskrit_root",
        "sanskrit_root_meaning",
        "sanskrit_root_class",
        "root",
        "root_has_verb",
        "root_group",
        "root_sign",
        "root_meaning",
        "root_base",
        "construction",
        "derivative",
        "suffix",
        "phonetic",
        "compound_type",
        "compound_construction",
        "source",
        "sutta",
        "example",
        "antonym",
        "synonym",
        "variant",
        "commentary",
        "notes",
        "sbs_notes",
        "link",
        "audio",
        "test",
        "feedback",
        "marks",
    ]

    def suttas_row(i: DpdHeadword) -> list[str]:
        fields = [
            i.id,
            i.lemma_1,
            *get_grammar_and_meaning(i),
            "",
            i.sanskrit,
            *get_root_info(i),
            *get_construction(i),
            i.sbs.discourses_source.replace("\n", "<br>") if i.sbs else None,
            i.sbs.discourses_sutta.replace("\n", "<br>") if i.sbs else None,
            i.sbs.discourses_example.replace("\n", "<br>") if i.sbs else None,
            i.antonym,
            i.synonym,
            i.variant,
            i.commentary.replace("\n", "<br>") if i.commentary else None,
            i.notes.replace("\n", "<br>") if i.notes else None,
            i.sbs.sbs_notes.replace("\n", "<br>")
            if i.sbs and i.sbs.sbs_notes
            else None,
            i.link.replace("\n", "<br>") if i.link else None,
            SBS_table_tools().generate_sbs_audio(i.lemma_clean),
            current_date,
            get_feedback(i, "suttas"),
        ]

        return none_to_empty(fields)

    # Save all suttas
    rows_total = (suttas_row(i) for i in dpd_db if _is_needed(i))
    rows_total_list = list(rows_total)
    output_path = os.path.join(dpspth.anki_csvs_dir, "pali_class", "suttas_class.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(rows_total_list)
    pr.green(f"{len(rows_total_list)} rows has been saved to csv")

    # Save the list of field names to a text file
    if dpspth.sbs_anki_style_dir.exists():
        pr.green("Saving field list to sbs directory.")
        field_list_path = dpspth.sbs_anki_style_dir / "field-list-suttas-class.md"
        with open(field_list_path, "w", encoding="utf-8") as file:
            file.write("# Field List: Suttas Class\n\n```\n")
            file.write("\n".join(columns_names))
            file.write("\n```\n")
    else:
        pr.red("sbs_anki_style_dir not found")


def root_phonetic_class(dpspth, dpd_db, unique_sbs_class_values):
    """Returns a list of rows for root and phonetic csvs."""
    pr.yellow_title("making root and phonetic csvs")

    def root_is_needed(i: DpdHeadword):
        return bool(i.sbs and i.sbs.class_anki and i.rt)

    def phonetic_is_needed(i: DpdHeadword):
        return bool(i.sbs and i.sbs.class_anki and i.phonetic)

    columns_names = [
        "id",
        "pali",
        "class_anki",
        "grammar",
        "neg",
        "verb",
        "trans",
        "plus_case",
        "meaning",
        "meaning_lit",
        "native",
        "sanskrit",
        "sanskrit_root",
        "sanskrit_root_meaning",
        "sanskrit_root_class",
        "root",
        "root_has_verb",
        "root_group",
        "root_sign",
        "root_meaning",
        "root_base",
        "construction",
        "derivative",
        "suffix",
        "phonetic",
        "compound_type",
        "compound_construction",
        "source_1",
        "sutta_1",
        "example_1",
        "source_2",
        "sutta_2",
        "example_2",
        "antonym",
        "synonym",
        "variant",
        "commentary",
        "notes",
        "sbs_notes",
        "link",
        "audio",
        "test",
        "feedback",
        "marks",
    ]

    def root_phonetic_row(i: DpdHeadword) -> list[str]:
        source, sutta, example = get_example_for_class(i.sbs, i)
        source_2, sutta_2, example_2 = get_unique_example_2(i.sbs)
        fields = [
            i.id,
            i.lemma_1,
            i.sbs.class_anki if i.sbs else None,
            *get_grammar_and_meaning(i),
            "",
            i.sanskrit,
            *get_root_info(i),
            *get_construction(i),
            source,
            sutta,
            example,
            source_2,
            sutta_2,
            example_2,
            i.antonym,
            i.synonym,
            i.variant,
            i.commentary.replace("\n", "<br>") if i.commentary else None,
            i.notes.replace("\n", "<br>") if i.notes else None,
            i.sbs.sbs_notes.replace("\n", "<br>") if i.sbs else None,
            i.link.replace("\n", "<br>") if i.link else None,
            SBS_table_tools().generate_sbs_audio(i.lemma_clean),
            current_date,
            get_feedback(i, "root-phonetic"),
        ]

        return none_to_empty(fields)

    all_sbs_class_values = [
        value for value in unique_sbs_class_values if 1 <= value <= 29
    ]

    # Save all root for basic classes to csv
    rows_total = []
    for sbs_class_value in all_sbs_class_values:
        rows = (
            root_phonetic_row(i)
            for i in dpd_db
            if root_is_needed(i) and i.sbs.class_anki == sbs_class_value
        )
        rows_total += rows
    rows_total_list = list(rows_total)
    output_path = os.path.join(dpspth.anki_csvs_dir, "pali_class", "roots_class.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(rows_total_list)
    pr.green(f"{len(rows_total_list)} rows has been saved to roots_class.csv")

    # Save all phonetic for basic classes to csv
    rows_total = []
    for sbs_class_value in all_sbs_class_values:
        rows = (
            root_phonetic_row(i)
            for i in dpd_db
            if phonetic_is_needed(i) and i.sbs.class_anki == sbs_class_value
        )
        rows_total += rows
    rows_total_list = list(rows_total)
    # sorted_rows = sorted(rows_total_list, key=lambda x: x[2]) # Sort rows based on class number
    output_path = os.path.join(dpspth.anki_csvs_dir, "pali_class", "phonetic_class.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(rows_total_list)
    pr.green(f"{len(rows_total_list)} rows has been saved to phonetic_class.csv")

    # Save the list of field names to a text file
    if dpspth.sbs_anki_style_dir.exists():
        pr.green("Saving field list to sbs directory.")
        field_list_path = dpspth.sbs_anki_style_dir / "field-list-roots-class.md"
        with open(field_list_path, "w", encoding="utf-8") as file:
            file.write("# Field List: Roots Class\n\n```\n")
            file.write("\n".join(columns_names))
            file.write("\n```\n")
    else:
        pr.red("sbs_anki_style_dir not found")


def vibhanga(dpspth, dpd_db):
    """Returns a list of rows for vibhanga csv."""
    pr.yellow_title("making vibhanga csv")

    # sources_names = ["VIN1", "VIN2"]

    def _is_needed(i: DpdHeadword):
        return bool(i.sbs and i.sbs.vib_source)

    columns_names = [
        "id",
        "pali",
        "grammar",
        "neg",
        "verb",
        "trans",
        "plus_case",
        "meaning",
        "meaning_lit",
        "native",
        "sanskrit",
        "sanskrit_root",
        "sanskrit_root_meaning",
        "sanskrit_root_class",
        "root",
        "root_has_verb",
        "root_group",
        "root_sign",
        "root_meaning",
        "root_base",
        "construction",
        "derivative",
        "suffix",
        "phonetic",
        "compound_type",
        "compound_construction",
        "source",
        "sutta",
        "example",
        "antonym",
        "synonym",
        "variant",
        "commentary",
        "notes",
        "link",
        "audio",
        "test",
        "feedback",
        "marks",
    ]

    def vibhanga_row(i: DpdHeadword) -> list[str]:
        fields = [
            i.id,
            i.lemma_1,
            *get_grammar_and_meaning(i),
            "",
            i.sanskrit,
            *get_root_info(i),
            *get_construction(i),
            i.sbs.vib_source.replace("\n", "<br>") if i.sbs else None,
            i.sbs.vib_sutta.replace("\n", "<br>") if i.sbs else None,
            i.sbs.vib_example.replace("\n", "<br>") if i.sbs else None,
            i.antonym,
            i.synonym,
            i.variant,
            i.commentary.replace("\n", "<br>") if i.commentary else None,
            i.notes.replace("\n", "<br>") if i.notes else None,
            i.link.replace("\n", "<br>") if i.link else None,
            SBS_table_tools().generate_sbs_audio(i.lemma_clean),
            current_date,
            get_feedback(i, "vibhanga"),
        ]
        return none_to_empty(fields)

    rows_total = [vibhanga_row(i) for i in dpd_db if _is_needed(i)]

    # Verify the column index for "source" and "example"
    source_column_index = columns_names.index("source")
    example_column_index = columns_names.index("example")

    # Sort rows based on the source column
    def natural_sort_key(text_to_sort):
        """
        Sorts strings in human order (natural sort).
        E.g., "file1.md", "file2.md", "file10.md"
        """

        def atoi(text_chunk):
            return int(text_chunk) if text_chunk.isdigit() else text_chunk.lower()

        return [atoi(c) for c in re.split(r"(\d+)", text_to_sort)]

    def clean_html_tags(text):
        if text:
            return re.sub(r"<\/?b>", "", text)
        return text

    sorted_rows_total_list = sorted(
        rows_total,
        key=lambda x: (
            natural_sort_key(x[source_column_index]),
            clean_html_tags(x[example_column_index]),
        ),
    )

    # Write sorted rows to CSV
    file_path = os.path.join(dpspth.anki_csvs_dir, "anki_vibhanga.csv")
    with open(file_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(sorted_rows_total_list)
    pr.green(f"{len(sorted_rows_total_list)} rows have been saved to csv")

    # Save the list of field names to a text file
    if dpspth.sbs_anki_style_dir.exists():
        pr.green("Saving field list to sbs directory.")
        field_list_path = dpspth.sbs_anki_style_dir / "field-list-vibhanga.md"
        with open(field_list_path, "w", encoding="utf-8") as file:
            file.write("# Field List: Vibhanga\n\n```\n")
            file.write("\n".join(columns_names))
            file.write("\n```\n")
    else:
        pr.red("sbs_anki_style_dir not found")


def native(dpspth, dpd_db):
    """Returns a list of rows for sbs_rus csv."""
    pr.yellow_title("making native csvs")

    def _is_needed(i: DpdHeadword):
        return bool(
            i.sbs
            and (
                i.sbs.class_anki
                or i.sbs.discourses_example
                or i.sbs.vib_example
                or i.sbs.sbs_index
            )
        )

    # Save ru for all sbs decks
    def ru_row(i: DpdHeadword) -> list[str]:
        if i.ru.ru_meaning_lit:
            ru_meaning = i.ru.ru_meaning + "; досл. " + i.ru.ru_meaning_lit
        else:
            ru_meaning = i.ru.ru_meaning

        fields = [
            i.id,
            ru_meaning,
        ]

        return none_to_empty(fields)

    ru_all_sbs = []
    rows = (ru_row(i) for i in dpd_db if _is_needed(i) and i.ru)
    ru_all_sbs += rows
    ru_all_sbs_list = list(ru_all_sbs)
    output_path = os.path.join(dpspth.anki_csvs_dir, "sbs_rus.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(ru_all_sbs_list)
    pr.green(f"{len(ru_all_sbs_list)} rows has been saved to sbs_rus.csv")


def main():
    """Makes anki csvs."""
    pr.tic()
    pr.yellow_title("exporting csvs for anki")

    pth = ProjectPaths()
    dpspth = DPSPaths()

    db_session = get_db_session(pth.dpd_db_path)
    dpd_db = (
        db_session.query(DpdHeadword)
        .options(joinedload(DpdHeadword.sbs), joinedload(DpdHeadword.ru))
        .all()
    )

    # make list of sbs classes
    unique_sbs_class_values = (
        db_session.query(SBS.class_anki).filter(SBS.class_anki != "").distinct().all()
    )
    unique_sbs_class_values = [value[0] for value in unique_sbs_class_values]
    unique_sbs_class_values.sort()

    dpd_db = sorted(dpd_db, key=lambda x: pali_sort_key(x.lemma_1))
    pr.green("db has been set up and sorted successfully")

    dhp(dpspth, dpd_db)
    sbs_per(dpspth, dpd_db)
    parittas(dpspth, dpd_db)
    dps(dpspth, dpd_db)
    classes(dpspth, dpd_db, unique_sbs_class_values)
    suttas(dpspth, dpd_db)
    root_phonetic_class(dpspth, dpd_db, unique_sbs_class_values)
    vibhanga(dpspth, dpd_db)
    native(dpspth, dpd_db)
    common_roots(db_session, dpspth)
    pr.toc()


if __name__ == "__main__":
    main()
