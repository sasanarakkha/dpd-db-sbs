"""Row values that the Anki CSVs and the Anki decks share: feedback link, paritta source and examples."""

import datetime

from db.models import SBS, DpdHeadword
from tools.clean_machine import clean_machine
from tools.sbs_table_functions import paragraphs_are_similar_sbs

current_date_year: str = datetime.datetime.now(datetime.UTC).date().strftime("%y-%m-%d")

sbs_ped_link: str = 'Spot a mistake? <a class="link" href="https://docs.google.com/forms/d/e/1FAIpQLScNC5v2gQbBCM3giXfYIib9zrp-WMzwJuf_iVXEMX2re4BFFw/viewform?usp=pp_url&entry.438735500'

dps_link: str = 'Нашли ошибку? <a class="link" href="https://docs.google.com/forms/d/1iMD9sCSWFfJAFCFYuG9HRIyrr9KFRy0nAOVApM998wM/viewform?usp=pp_url&entry.438735500'

PARITTA_CHANTS: list[str] = ["Karaṇīya-metta-sutta", "Ratana-sutta", "Maṅgala-sutta"]

# (source, sutta, example) fields of the SBS table, best first
CLASS_EXAMPLE_PRIORITY: list[tuple[str, str, str]] = [
    ("class_source", "class_sutta", "class_example"),
    ("sbs_source_1", "sbs_sutta_1", "sbs_example_1"),
    ("sbs_source_2", "sbs_sutta_2", "sbs_example_2"),
    ("dhp_source", "dhp_sutta", "dhp_example"),
    ("pat_source", "pat_sutta", "pat_example"),
    ("vib_source", "vib_sutta", "vib_example"),
    ("discourses_source", "discourses_sutta", "discourses_example"),
]


def to_br(text: str | None) -> str:
    """Line breaks as `<br>`; empty text for None."""
    return text.replace("\n", "<br>") if text else ""


def get_feedback(i: DpdHeadword, deck_name: str) -> str:
    """Get the feedback link for a given deck. The dps deck is Russian."""
    entry = f"{i.lemma_1}&entry.1433863141={deck_name.upper()}-{current_date_year}"
    if deck_name == "dps":
        return f"""{dps_link}={entry}">Пожалуйста сообщите.</a>"""
    return f"""{sbs_ped_link}={entry}">Fix it here.</a>"""


def get_paritta_source(i: DpdHeadword) -> tuple[str, str, str]:
    """Get (source, sutta, example) of the first SBS example from a paritta chant."""
    if not i.sbs:
        return "", "", ""
    for source, sutta, example, chant in (
        (
            i.sbs.sbs_source_1,
            i.sbs.sbs_sutta_1,
            i.sbs.sbs_example_1,
            i.sbs.sbs_chant_pali_1,
        ),
        (
            i.sbs.sbs_source_2,
            i.sbs.sbs_sutta_2,
            i.sbs.sbs_example_2,
            i.sbs.sbs_chant_pali_2,
        ),
    ):
        if any(chant_name in chant for chant_name in PARITTA_CHANTS):
            return to_br(source), to_br(sutta), to_br(example)
    return "", "", ""


def get_example_for_class(i: DpdHeadword) -> tuple[str, str, str]:
    """Get the first available (source, sutta, example): SBS examples first, then the main ones."""
    if not i.sbs:
        return "", "", ""
    for source_name, sutta_name, example_name in CLASS_EXAMPLE_PRIORITY:
        if example := getattr(i.sbs, example_name, None):
            return (
                to_br(getattr(i.sbs, source_name, None)),
                to_br(getattr(i.sbs, sutta_name, None)),
                to_br(example),
            )
    if i.source_1:
        return to_br(i.source_1), to_br(i.sutta_1), to_br(i.example_1)
    if i.source_2:
        return to_br(i.source_2), to_br(i.sutta_2), to_br(i.example_2)
    return "", "", ""


def get_example_for_dps(i: DpdHeadword) -> tuple[str, str, str]:
    """Get (source, sutta, example) for the Russian deck: the main example, or else the class one.

    All three come from one place, so an example never gets another one's source.
    """
    if i.example_1:
        return to_br(i.source_1), to_br(i.sutta_1), to_br(i.example_1)
    return get_example_for_class(i)


def get_unique_example_2(sbs: SBS | None) -> tuple[str, str, str]:
    """
    Checks i.sbs.class_example against other example fields for similarity (factor 0.7).
    Returns the source, sutta, and example of the first unique instance found
    in the priority list.
    """
    if not sbs:
        return "", "", ""

    class_example_cleaned = clean_machine(sbs.class_example)
    if not class_example_cleaned:
        return "", "", ""

    # the first one is the class example itself
    for source_name, sutta_name, example_name in CLASS_EXAMPLE_PRIORITY[1:]:
        example = getattr(sbs, example_name, None)
        example_cleaned = clean_machine(example) if example else ""
        if (
            example_cleaned
            and not paragraphs_are_similar_sbs(
                class_example_cleaned, example_cleaned, 0.7
            )
            and class_example_cleaned not in example_cleaned
            and example_cleaned not in class_example_cleaned
        ):
            return (
                to_br(getattr(sbs, source_name, None)),
                to_br(getattr(sbs, sutta_name, None)),
                to_br(example),
            )

    return "", "", ""
