"""SBS Anki deck configuration."""

import datetime
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from db.models import DpdHeadword
from scripts.export.anki_rows_sbs import (
    PARITTA_CHANTS,
    get_example_for_class,
    get_example_for_dps,
    get_feedback,
    get_paritta_source,
    get_unique_example_2,
    to_br,
)
from tools.sbs_table_functions import SBS_table_tools

current_date: str = datetime.datetime.now(datetime.UTC).date().strftime("%m-%d")
_SBS_TOOLS: SBS_table_tools = SBS_table_tools()


@dataclass
class DeckSpec:
    deck_name: str
    model_name: str
    csv_path_attr: str  # Path relative to dpspth.anki_csvs_dir or similar
    slug: str  # For .apkg filename
    source: Literal["db", "csv"]
    field_map: dict[str, Callable[[Any], str]]
    updates_tags: bool = False
    creates_new_notes: bool = True


# --- Producers for field_map ---


def get_root_key(i: DpdHeadword) -> str:
    if i.rt is not None:
        return re.sub(r" \d*$", "", i.root_key)
    return ""


def get_construction(i: DpdHeadword) -> str:
    return to_br(i.construction)


def get_phonetic(i: DpdHeadword) -> str:
    return to_br(i.phonetic)


def _base_db_fields() -> dict[str, Callable[[DpdHeadword], str]]:
    """Field lambdas shared across all DB-sourced decks; unique fields override or extend."""
    return {
        "id": lambda i: str(i.id),
        "pali": lambda i: i.lemma_1,
        "grammar": lambda i: i.grammar,
        "neg": lambda i: i.neg,
        "verb": lambda i: i.verb,
        "trans": lambda i: i.trans,
        "plus_case": lambda i: i.plus_case,
        "meaning": lambda i: i.meaning_1 or i.meaning_2,
        "meaning_lit": lambda i: i.meaning_lit,
        "native": lambda i: "",
        "sanskrit": lambda i: i.sanskrit,
        "sanskrit_root": lambda i: i.rt.sanskrit_root if i.rt is not None else "",
        "sanskrit_root_meaning": lambda i: (
            i.rt.sanskrit_root_meaning if i.rt is not None else ""
        ),
        "sanskrit_root_class": lambda i: (
            i.rt.sanskrit_root_class if i.rt is not None else ""
        ),
        "root": get_root_key,
        "root_has_verb": lambda i: i.rt.root_has_verb if i.rt is not None else "",
        "root_group": lambda i: str(i.rt.root_group) if i.rt is not None else "",
        "root_sign": lambda i: i.root_sign if i.rt is not None else "",
        "root_meaning": lambda i: i.rt.root_meaning if i.rt is not None else "",
        "root_base": lambda i: i.root_base if i.rt is not None else "",
        "construction": get_construction,
        "derivative": lambda i: i.derivative,
        "suffix": lambda i: i.suffix,
        "phonetic": get_phonetic,
        "compound_type": lambda i: i.compound_type,
        "compound_construction": lambda i: i.compound_construction,
        "antonym": lambda i: i.antonym,
        "synonym": lambda i: i.synonym,
        "variant": lambda i: i.variant,
        "commentary": lambda i: to_br(i.commentary),
        "notes": lambda i: to_br(i.notes),
        "link": lambda i: to_br(i.link),
        "audio": lambda i: _SBS_TOOLS.generate_sbs_audio(i.lemma_clean),
        "test": lambda i: current_date,
    }


# SUTTAS_PREFIX_MAP maps discourses_source prefix -> full subdeck name
SUTTAS_PREFIX_MAP: dict[str, str] = {
    "MN107": "Suttas Advanced Pali Class::1.MN107",
    "SN56": "Suttas Advanced Pali Class::2.SN56",
    "SN22": "Suttas Advanced Pali Class::3.SN22",
    "SN35": "Suttas Advanced Pali Class::4.SN35",
    "SN12": "Suttas Advanced Pali Class::5.SN12",
    "SN47": "Suttas Advanced Pali Class::6.SN47",
    "SN46": "Suttas Advanced Pali Class::7.SN46",
    "SN45": "Suttas Advanced Pali Class::8.SN45",
    "SN43": "Suttas Advanced Pali Class::9.SN43",
}

VOCAB_CLASS_RANGE = range(1, 30)

# One Anki note type per grammar CSV: the "Grammar Pali Class" deck mixes
# grammar, sandhi and abbreviation cards, and each CSV must create its own type.
GRAMMAR_CSV_MODELS: dict[str, str] = {
    "cl_sum_gramm.csv": "pali class Grammar",
    "cl_sum_sandhi.csv": "pali class Sandhi",
    "cl_sum_abbr.csv": "pali class abbrev",
}

DECKS: list[DeckSpec] = [
    DeckSpec(
        deck_name="Common Roots Pali Class",
        model_name="common roots",
        csv_path_attr="pali_class/common_roots.csv",
        slug="common_roots",
        source="csv",
        field_map={
            "root": lambda row: row.get("root", ""),
            "root_clean": lambda row: row.get("root_clean", ""),
            "sanskrit_root": lambda row: row.get("sanskrit_root", ""),
            "root_group": lambda row: row.get("root_group", ""),
            "root_sign": lambda row: row.get("root_sign", ""),
            "root_meaning": lambda row: row.get("root_meaning", ""),
            "main_verb": lambda row: row.get("main_verb", ""),
            "examples": lambda row: row.get("examples", ""),
            "native": lambda row: row.get("native", ""),
            "test": lambda row: row.get("test", ""),
            "feedback": lambda row: row.get("feedback", ""),
        },
    ),
    DeckSpec(
        deck_name="Grammar Pali Class",
        model_name="pali class abbrev",
        csv_path_attr="grammar",
        slug="grammar_pali_class",
        source="csv",
        creates_new_notes=True,
        field_map={
            "id": lambda row: str(row.get("id", "")),
            "abbrev": lambda row: row.get("abbrev", ""),
            "meaning": lambda row: row.get("meaning", ""),
            "pali": lambda row: row.get("pali", ""),
            "example": lambda row: row.get("example", ""),
            "explanation": lambda row: row.get("explanation", ""),
            "type": lambda row: row.get("type", ""),
            "feedback": lambda row: row.get("feedback", ""),
            "test": lambda row: row.get("test", ""),
            # For other models, fields will be mapped if they exist in row
            "gramma": lambda row: row.get("gramma", ""),
            "of": lambda row: row.get("of", ""),
            "eng": lambda row: row.get("eng", ""),
            "related": lambda row: row.get("related", ""),
            "decl-con": lambda row: row.get("decl-con", ""),
            "pattern": lambda row: row.get("pattern", ""),
            "native": lambda row: row.get("native", ""),
            "sandhi": lambda row: row.get("sandhi", ""),
            "details": lambda row: row.get("details", ""),
            "result": lambda row: row.get("result", ""),
            "meeting": lambda row: row.get("meeting", ""),
        },
    ),
    DeckSpec(
        deck_name="Pali Bhikkhu Vibhanga",
        model_name="Vibhanga",
        csv_path_attr="anki_vibhanga.csv",
        slug="pali_bhikkhu_vibhanga",
        source="db",
        field_map={
            **_base_db_fields(),
            "source": lambda i: to_br(i.sbs.vib_source) if i.sbs else "",
            "sutta": lambda i: to_br(i.sbs.vib_sutta) if i.sbs else "",
            "example": lambda i: to_br(i.sbs.vib_example) if i.sbs else "",
            "feedback": lambda i: get_feedback(i, "vibhanga"),
        },
    ),
    DeckSpec(
        deck_name="Pali DHP vocab",
        model_name="DHP Vocab",
        csv_path_attr="anki_dhp.csv",
        slug="pali_dhp_vocab",
        source="db",
        field_map={
            **_base_db_fields(),
            "source": lambda i: to_br(i.sbs.dhp_source) if i.sbs else "",
            "sutta": lambda i: to_br(i.sbs.dhp_sutta) if i.sbs else "",
            "example": lambda i: to_br(i.sbs.dhp_example) if i.sbs else "",
            "translation": lambda i: (
                _SBS_TOOLS.get_dhp_translation(i.sbs.dhp_source) if i.sbs else ""
            ),
            "feedback": lambda i: get_feedback(i, "dhp"),
        },
    ),
    DeckSpec(
        deck_name="Pali Parittas",
        model_name="Paritta",
        csv_path_attr="anki_parittas.csv",
        slug="pali_parittas",
        source="db",
        field_map={
            "id": lambda i: str(i.id),
            "pali": lambda i: i.lemma_1,
            "grammar": lambda i: i.grammar,
            "meaning": lambda i: i.meaning_1 or i.meaning_2,
            "meaning_lit": lambda i: i.meaning_lit,
            "root": get_root_key,
            "root_group": lambda i: str(i.rt.root_group) if i.rt else "",
            "root_sign": lambda i: i.root_sign if i.rt else "",
            "root_meaning": lambda i: i.rt.root_meaning if i.rt else "",
            "root_base": lambda i: i.root_base if i.rt else "",
            "construction": get_construction,
            "source": lambda i: get_paritta_source(i)[0],
            "sutta": lambda i: get_paritta_source(i)[1],
            "example": lambda i: get_paritta_source(i)[2],
            "audio": lambda i: _SBS_TOOLS.generate_sbs_audio(i.lemma_clean),
            "test": lambda i: current_date,
            "feedback": lambda i: get_feedback(i, "paritta"),
        },
    ),
    DeckSpec(
        deck_name="Pali Patimokkha Word By Word",
        model_name="Pātimokkha word by word",
        csv_path_attr="anki_patimokkha.csv",
        slug="pali_patimokkha_word_by_word",
        source="csv",
        field_map={
            "pali": lambda row: row.get("pali", ""),
            "pos": lambda row: row.get("pos", ""),
            "grammar": lambda row: row.get("grammar", ""),
            "case": lambda row: row.get("case", ""),
            "native": lambda row: row.get("native", ""),
            "meaning": lambda row: row.get("meaning", ""),
            "meaning_lit": lambda row: row.get("meaning_lit", ""),
            "root": lambda row: row.get("root", ""),
            "root_gp": lambda row: row.get("root_gp", ""),
            "root_sign": lambda row: row.get("root_sign", ""),
            "base": lambda row: row.get("base", ""),
            "construction": lambda row: row.get("construction", ""),
            "compound_type": lambda row: row.get("compound_type", ""),
            "compound_construction": lambda row: row.get("compound_construction", ""),
            "variant": lambda row: row.get("variant", ""),
            "abbrev": lambda row: row.get("abbrev", ""),
            "source": lambda row: row.get("source", ""),
            "sentence": lambda row: row.get("sentence", ""),
            "commentary": lambda row: row.get("commentary", ""),
            "test": lambda row: row.get("test", ""),
            "order": lambda row: row.get("order", ""),
            "feedback": lambda row: row.get("feedback", ""),
            "web_link": lambda row: row.get("web_link", ""),
            "notez": lambda row: row.get("notez", ""),
        },
    ),
    DeckSpec(
        deck_name="Phonetic Changes Pali Class",
        model_name="Phonetic Class",
        csv_path_attr="pali_class/phonetic_class.csv",
        slug="phonetic_changes_pali_class",
        source="db",
        field_map={
            **_base_db_fields(),
            "class_anki": lambda i: str(i.sbs.class_anki) if i.sbs else "",
            "source_1": lambda i: get_example_for_class(i)[0],
            "sutta_1": lambda i: get_example_for_class(i)[1],
            "example_1": lambda i: get_example_for_class(i)[2],
            "source_2": lambda i: get_unique_example_2(i.sbs)[0],
            "sutta_2": lambda i: get_unique_example_2(i.sbs)[1],
            "example_2": lambda i: get_unique_example_2(i.sbs)[2],
            "sbs_notes": lambda i: to_br(i.sbs.sbs_notes) if i.sbs else "",
            "feedback": lambda i: get_feedback(i, "root-phonetic"),
        },
    ),
    DeckSpec(
        deck_name="Roots Pali Class",
        model_name="Roots Class",
        csv_path_attr="pali_class/roots_class.csv",
        slug="roots_pali_class",
        source="db",
        field_map={
            **_base_db_fields(),
            "class_anki": lambda i: str(i.sbs.class_anki) if i.sbs else "",
            "source_1": lambda i: get_example_for_class(i)[0],
            "sutta_1": lambda i: get_example_for_class(i)[1],
            "example_1": lambda i: get_example_for_class(i)[2],
            "source_2": lambda i: get_unique_example_2(i.sbs)[0],
            "sutta_2": lambda i: get_unique_example_2(i.sbs)[1],
            "example_2": lambda i: get_unique_example_2(i.sbs)[2],
            "sbs_notes": lambda i: to_br(i.sbs.sbs_notes) if i.sbs else "",
            "feedback": lambda i: get_feedback(i, "root-phonetic"),
        },
    ),
    DeckSpec(
        deck_name="SBS Pali-English Vocab",
        model_name="SBS Vocab",
        csv_path_attr="anki_sbs.csv",
        slug="sbs_pali_english_vocab",
        source="db",
        updates_tags=True,
        field_map={
            **_base_db_fields(),
            "sbs_meaning": lambda i: i.sbs.sbs_meaning if i.sbs else "",
            "sbs_source_1": lambda i: to_br(i.sbs.sbs_source_1) if i.sbs else "",
            "sbs_sutta_1": lambda i: to_br(i.sbs.sbs_sutta_1) if i.sbs else "",
            "sbs_example_1": lambda i: to_br(i.sbs.sbs_example_1) if i.sbs else "",
            "sbs_chant_pali_1": lambda i: i.sbs.sbs_chant_pali_1 if i.sbs else "",
            "sbs_chant_eng_1": lambda i: i.sbs.sbs_chant_eng_1 if i.sbs else "",
            "sbs_chapter_1": lambda i: str(i.sbs.sbs_chapter_1) if i.sbs else "",
            "sbs_source_2": lambda i: to_br(i.sbs.sbs_source_2) if i.sbs else "",
            "sbs_sutta_2": lambda i: to_br(i.sbs.sbs_sutta_2) if i.sbs else "",
            "sbs_example_2": lambda i: to_br(i.sbs.sbs_example_2) if i.sbs else "",
            "sbs_chant_pali_2": lambda i: i.sbs.sbs_chant_pali_2 if i.sbs else "",
            "sbs_chant_eng_2": lambda i: i.sbs.sbs_chant_eng_2 if i.sbs else "",
            "sbs_chapter_2": lambda i: str(i.sbs.sbs_chapter_2) if i.sbs else "",
            "sbs_notes": lambda i: to_br(i.sbs.sbs_notes) if i.sbs else "",
            "sbs_index": lambda i: str(i.sbs.sbs_index) if i.sbs else "",
            "feedback": lambda i: get_feedback(i, "sbs"),
        },
    ),
    DeckSpec(
        deck_name="Suttas Advanced Pali Class",
        model_name="Advanced Suttas",
        csv_path_attr="pali_class/suttas_class.csv",
        slug="suttas_advanced_pali_class",
        source="db",
        field_map={
            **_base_db_fields(),
            "source": lambda i: to_br(i.sbs.discourses_source) if i.sbs else "",
            "sutta": lambda i: to_br(i.sbs.discourses_sutta) if i.sbs else "",
            "example": lambda i: to_br(i.sbs.discourses_example) if i.sbs else "",
            "sbs_notes": lambda i: to_br(i.sbs.sbs_notes) if i.sbs else "",
            "feedback": lambda i: get_feedback(i, "suttas"),
        },
    ),
    DeckSpec(
        deck_name="Vocab Pali Class",
        model_name="pali class Vocab",
        csv_path_attr="pali_class/class_all.csv",
        slug="vocab_pali_class",
        source="db",
        field_map={
            **_base_db_fields(),
            "class_anki": lambda i: str(i.sbs.class_anki) if i.sbs else "",
            "source": lambda i: get_example_for_class(i)[0],
            "sutta": lambda i: get_example_for_class(i)[1],
            "example": lambda i: get_example_for_class(i)[2],
            "translation": lambda i: i.sbs.class_example_translation if i.sbs else "",
            "extra": lambda i: i.sbs.class_extra if i.sbs else "",
            "sbs_notes": lambda i: to_br(i.sbs.sbs_notes) if i.sbs else "",
            "feedback": lambda i: get_feedback(i, "class"),
        },
    ),
    DeckSpec(
        deck_name="Пали Словарь",
        model_name="Pāli",
        csv_path_attr="anki_dps.csv",
        slug="pali_slovar",
        source="db",
        field_map={
            **_base_db_fields(),
            "ru_meaning": lambda i: i.ru.ru_meaning if i.ru else "",
            "ru_meaning_lit": lambda i: i.ru.ru_meaning_lit if i.ru else "",
            "sbs_meaning": lambda i: i.sbs.sbs_meaning if i.sbs else "",
            "sanskrit_root_ru_meaning": lambda i: (
                i.rt.sanskrit_root_ru_meaning if i.rt else ""
            ),
            "root_ru_meaning": lambda i: i.rt.root_ru_meaning if i.rt else "",
            "source_1": lambda i: get_example_for_dps(i)[0],
            "sutta_1": lambda i: get_example_for_dps(i)[1],
            "example_1": lambda i: get_example_for_dps(i)[2],
            "source_2": lambda i: to_br(i.source_2),
            "sutta_2": lambda i: to_br(i.sutta_2),
            "example_2": lambda i: to_br(i.example_2),
            "sbs_notes": lambda i: to_br(i.sbs.sbs_notes) if i.sbs else "",
            "ru_notes": lambda i: to_br(i.ru.ru_notes) if i.ru else "",
            "feedback": lambda i: get_feedback(i, "dps"),
        },
    ),
]


def deck_selector(i: DpdHeadword) -> list[str]:
    """Return a list of target deck names for this headword."""
    target_decks = []

    if not i.sbs:
        return []

    if i.sbs.sbs_index:
        target_decks.append("SBS Pali-English Vocab")
    if i.sbs.dhp_source:
        target_decks.append("Pali DHP vocab")
    sources = [i.sbs.sbs_chant_pali_1 or "", i.sbs.sbs_chant_pali_2 or ""]
    if any(chant_name in source for source in sources for chant_name in PARITTA_CHANTS):
        target_decks.append("Pali Parittas")
    if i.sbs.vib_source:
        target_decks.append("Pali Bhikkhu Vibhanga")
    if i.sbs.class_anki:
        class_num = i.sbs.class_anki
        if 1 <= class_num <= 29:
            target_decks.append(f"Vocab Pali Class::{str(class_num).zfill(2)}.Class")
        else:
            target_decks.append("Vocab Pali Class")
    if i.sbs.class_anki and i.rt:
        target_decks.append("Roots Pali Class")
    if i.sbs.class_anki and i.phonetic:
        target_decks.append("Phonetic Changes Pali Class")
    if i.sbs.discourses_example:
        matched_subdeck = None
        if i.sbs.discourses_source:
            for line in i.sbs.discourses_source.split("<br>"):
                for prefix, subdeck in SUTTAS_PREFIX_MAP.items():
                    if line.startswith(prefix):
                        matched_subdeck = subdeck
                        break
                if matched_subdeck:
                    break
        target_decks.append(matched_subdeck or "Suttas Advanced Pali Class")
    if (
        i.sbs.class_anki
        or i.sbs.discourses_example
        or i.sbs.vib_example
        or i.sbs.pat_example
        or i.sbs.dhp_example
        or i.sbs.sbs_index
    ):
        target_decks.append("Пали Словарь")

    return list(dict.fromkeys(target_decks))
