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
import json
import os
import re
from difflib import SequenceMatcher
from pathlib import Path

from sqlalchemy import func
from sqlalchemy.orm import joinedload

from db.db_helpers import get_db_session
from db.models import SBS, DpdHeadword, DpdRoot
from scripts.export.anki_rows_sbs import current_date_year, sbs_ped_link
from scripts.export.sbs_anki_deck_config import (
    DECKS,
    VOCAB_CLASS_RANGE,
    DeckSpec,
    deck_selector,
)
from tools.pali_sort_key import pali_sort_key
from tools.paths import ProjectPaths
from tools.paths_dps import DPSPaths
from tools.printer import printer as pr
from tools.sbs_table_functions import recalculate_all_sbs_indices

current_date = datetime.datetime.now(datetime.UTC).date().strftime("%m-%d")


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
        writer.writerow(["root", "root_ru_meaning"])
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


SCHEMA_PATH = Path(__file__).resolve().parent / "sbs_anki_schema_snapshot.json"

# deck name: (title, file name) of its field-list page.
# The Phonetic deck has the columns of the Roots deck.
FIELD_LIST_PAGES: dict[str, tuple[str, str]] = {
    "Pali DHP vocab": ("Dhp", "field-list-dhp.md"),
    "SBS Pali-English Vocab": ("SBS Vocab", "field-list-sbs.md"),
    "Pali Parittas": ("Parittas", "field-list-parittas.md"),
    "Пали Словарь": ("Dps", "field-list-dps.md"),
    "Vocab Pali Class": ("Vocab Class", "field-list-vocab-class.md"),
    "Suttas Advanced Pali Class": ("Suttas Class", "field-list-suttas-class.md"),
    "Roots Pali Class": ("Roots Class", "field-list-roots-class.md"),
    "Pali Bhikkhu Vibhanga": ("Vibhanga", "field-list-vibhanga.md"),
}


def deck_columns(deck_name: str) -> list[str]:
    """The fields of the deck's note type, in their order."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return schema[deck_name]["fields"]


def words_of_decks(dpd_db: list[DpdHeadword]) -> dict[str, list[DpdHeadword]]:
    """{database deck name: its words, in the order of `dpd_db`}."""
    words: dict[str, list[DpdHeadword]] = {
        deck.deck_name: [] for deck in DECKS if deck.source == "db"
    }
    for i in dpd_db:
        for target in deck_selector(i):
            words[target.split("::")[0]].append(i)
    return words


def deck_row(deck: DeckSpec, columns: list[str], i: DpdHeadword) -> list[str]:
    """One CSV row. `marks` is written only for a deck with tags."""
    fields = [deck.field_map[name](i) for name in columns if name != "marks"]
    if deck.updates_tags:
        fields.append(join(i.sbs.sbs_chant_pali_1, i.sbs.sbs_chant_pali_2))
    return none_to_empty(fields)


def _natural_sort_key(text: str) -> list[int | str]:
    """Human order: "VIN1.2" before "VIN1.10"."""
    return [int(c) if c.isdigit() else c.lower() for c in re.split(r"(\d+)", text)]


def sort_rows(
    deck_name: str, columns: list[str], rows: list[list[str]]
) -> list[list[str]]:
    """The rows in the order of the deck's file; most decks keep the Pāḷi order.

    The class decks also leave out the classes outside VOCAB_CLASS_RANGE.
    """
    if "class_anki" in columns:
        number = columns.index("class_anki")
        basic = [row for row in rows if int(row[number]) in VOCAB_CLASS_RANGE]
        return sorted(basic, key=lambda row: int(row[number]))

    if deck_name == "Pali DHP vocab":
        source = columns.index("source")
        return sorted(rows, key=lambda row: int(re.findall(r"\d+", row[source])[0]))

    if deck_name == "Pali Parittas":
        source = columns.index("source")
        return sorted(rows, key=lambda row: row[source])

    if deck_name == "Pali Bhikkhu Vibhanga":
        source, example = columns.index("source"), columns.index("example")
        return sorted(
            rows,
            key=lambda row: (
                _natural_sort_key(row[source]),
                re.sub(r"</?b>", "", row[example]),
            ),
        )

    return rows


def write_csv(path: Path, rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, delimiter="\t").writerows(rows)
    pr.green(f"{len(rows)} rows has been saved to {path.name}")


def write_field_list(dpspth: DPSPaths, deck_name: str, columns: list[str]) -> None:
    """Save the list of field names for study-tools."""
    if not dpspth.sbs_anki_style_dir.exists():
        pr.red("sbs_anki_style_dir not found")
        return
    title, file_name = FIELD_LIST_PAGES[deck_name]
    fields = "\n".join(columns)
    (dpspth.sbs_anki_style_dir / file_name).write_text(
        f"# Field List: {title}\n\n```\n{fields}\n```\n", encoding="utf-8"
    )


def write_class_files(
    dpspth: DPSPaths,
    words: list[DpdHeadword],
    rows: list[list[str]],
    class_numbers: list[int],
) -> None:
    """The files for each class, from the words and rows of the Vocab deck."""
    columns = deck_columns("Vocab Pali Class")
    number = columns.index("class_anki")
    class_dir = Path(dpspth.anki_csvs_dir) / "pali_class" / "classes"

    for class_number in class_numbers:
        write_csv(
            class_dir / f"class_{class_number}.csv",
            [row for row in rows if int(row[number]) == class_number],
        )

    def ru_classes_row(i: DpdHeadword) -> list[str]:
        if i.ru.ru_meaning_lit:
            ru_meaning = i.ru.ru_meaning + "; досл. " + i.ru.ru_meaning_lit
        else:
            ru_meaning = i.ru.ru_meaning
        return none_to_empty([i.id, ru_meaning])

    basic = [i for i in words if i.sbs.class_anki in VOCAB_CLASS_RANGE]
    write_csv(
        class_dir.parent / "class_ru.csv",
        [
            ru_classes_row(i)
            for i in sorted(basic, key=lambda i: i.sbs.class_anki)
            if i.ru and i.ru.ru_meaning
        ],
    )

    write_csv(class_dir / "class_total.csv", rows)
    write_csv(
        class_dir / "class_upcoming.csv",
        [row for row in rows if int(row[number]) not in VOCAB_CLASS_RANGE],
    )


def deck_csvs(
    dpspth: DPSPaths, dpd_db: list[DpdHeadword], class_numbers: list[int]
) -> None:
    """Write the CSV of every database deck, the class files and the field lists."""
    words = words_of_decks(dpd_db)
    for deck in DECKS:
        if deck.source != "db":
            continue
        pr.yellow_title(f"making {deck.deck_name} csv")
        columns = deck_columns(deck.deck_name)
        rows = [deck_row(deck, columns, i) for i in words[deck.deck_name]]
        write_csv(
            Path(dpspth.anki_csvs_dir) / deck.csv_path_attr,
            sort_rows(deck.deck_name, columns, rows),
        )
        if deck.deck_name in FIELD_LIST_PAGES:
            write_field_list(dpspth, deck.deck_name, columns)
        if deck.deck_name == "Vocab Pali Class":
            write_class_files(dpspth, words[deck.deck_name], rows, class_numbers)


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
                or i.sbs.dhp_example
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
    # importing a line without Russian text erases what the reader typed into `native`
    rows = (ru_row(i) for i in dpd_db if _is_needed(i) and i.ru and i.ru.ru_meaning)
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

    # before the main query: its commit expires all loaded words
    recalculate_all_sbs_indices(
        db_session,
        db_session.query(DpdHeadword)
        .join(SBS, SBS.id == DpdHeadword.id)
        .options(joinedload(DpdHeadword.sbs))
        .all(),
    )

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

    deck_csvs(dpspth, dpd_db, unique_sbs_class_values)
    native(dpspth, dpd_db)
    common_roots(db_session, dpspth)
    pr.toc()


if __name__ == "__main__":
    main()
