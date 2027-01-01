"""Show the characters that do not belong in our SBS and Russian columns, and the rows they stand in.

Most lists come from upstream's script beside this one. Here stand only those for our own columns."""

import re
from collections import defaultdict
from collections.abc import Iterable

from db.db_helpers import get_db_session
from db.models import SBS, DpdRoot, Russian
from db_tests.single.test_allowable_characters import (
    AllowableCharacters as Upstream,
)
from db_tests.single.test_allowable_characters import join_allowed
from tools.pali_alphabet import (
    english_alphabet,
    english_capitals,
    pali_alphabet,
    sanskrit_alphabet,
)
from tools.paths import ProjectPaths
from tools.printer import printer as pr
from tools.unicode_char import unicode_char


class AllowableCharacters(Upstream):
    """Upstream's lists, and the characters allowable in each of our own columns."""

    # --------------------------------------------------
    # fixed forms and characters that only our columns have
    # --------------------------------------------------

    source_remarks = ["\\(simpl\\)", "\\(modif\\)"]

    ai_translation_mark = ["\\[пер\\. ИИ\\]"]

    sutta_number = ["[A-Z]{2,4}\\d"]  #   SN56.11 in names of suttas

    number_ru = ["№"]

    # --------------------------------------------------
    # allowable characters for Russian fields
    # --------------------------------------------------

    ru_meaning_allowed = (
        # letters, those with a mark first: otherwise only their plain letter is found
        Upstream.cyrillic_pali
        + Upstream.cyrillic_characters
        + Upstream.cyrillic_capitals
        +
        # digits
        Upstream.digits
        + Upstream.super_digits
        +
        # punctuation
        Upstream.space
        + Upstream.comma
        + Upstream.semicolon
        + Upstream.fullstop
        + Upstream.exclamation
        + Upstream.question
        + Upstream.apostrophe
        + Upstream.brackets
        + Upstream.percent
        + Upstream.forward_slash
        + Upstream.dot_dot_dot
        + Upstream.star
        + Upstream.root
        + Upstream.equals
        + Upstream.ampersand
        + Upstream.dash
        + number_ru
        + Upstream.quote
    )

    root_meaning_ru_allowed = (
        Upstream.cyrillic_characters + Upstream.space + Upstream.comma
    )

    ru_notes_allowed = (
        ai_translation_mark
        + pali_alphabet
        + Upstream.pali_capitals
        + Upstream.cyrillic_characters
        + Upstream.cyrillic_capitals
        + english_capitals
        + sanskrit_alphabet
        + Upstream.sanskrit_capitals
        + Upstream.german_characters
        + Upstream.digits
        + Upstream.space
        + Upstream.comma
        + Upstream.semicolon
        + Upstream.colon
        + Upstream.fullstop
        + Upstream.exclamation
        + Upstream.question
        + Upstream.apostrophe
        + Upstream.dash
        + Upstream.dot_dot_dot
        + Upstream.new_line
        + Upstream.plus
        + Upstream.star
        + Upstream.root
        + Upstream.equals  # in measures 1x = 12y
        + Upstream.forward_slash  # in fractions 1/12th
        + Upstream.greater_than  # in derivations na > an
        + Upstream.brackets
        + Upstream.bold
        + Upstream.italic
        + Upstream.section
        + number_ru
        + Upstream.niggahitas
        + Upstream.quote
    )

    # --------------------------------------------------
    # allowable characters for SBS fields
    # --------------------------------------------------

    sbs_source_allowed = (
        source_remarks
        + english_capitals
        + Upstream.source
        + english_alphabet
        + Upstream.digits
        + Upstream.space
        + Upstream.fullstop
        + Upstream.dash
    )

    sbs_chant_pali_allowed = (
        pali_alphabet
        + Upstream.pali_capitals
        + english_capitals
        + Upstream.space
        + Upstream.apostrophe
        + Upstream.dash
    )

    sbs_chant_english_allowed = (
        pali_alphabet
        + english_alphabet
        + english_capitals
        + Upstream.space
        + Upstream.apostrophe
        + Upstream.dash
        + Upstream.quote
        + Upstream.comma
    )

    sbs_chapter_allowed = (
        pali_alphabet + english_alphabet + english_capitals + Upstream.space
    )

    sbs_translation_allowed = (
        english_alphabet
        + pali_alphabet
        + Upstream.pali_capitals
        + english_capitals
        + Upstream.space
        + Upstream.comma
        + Upstream.semicolon
        + Upstream.colon
        + Upstream.fullstop
        + Upstream.exclamation
        + Upstream.question
        + Upstream.apostrophe
        + Upstream.dash
        + Upstream.dot_dot_dot
        + Upstream.new_line
        + Upstream.brackets
        + Upstream.square_brackets
        + Upstream.equals
        + Upstream.forward_slash
        + Upstream.quote
    )

    extra_allowed = ["extra"]

    # --------------------------------------------------
    # test data, tuple of column and allowable characters
    # --------------------------------------------------

    sbs_data = [
        ("sbs_meaning", Upstream.meaning_1_allowed),
        ("class_anki", Upstream.digits),
        ("sbs_class", Upstream.digits),
        ("sbs_source_1", sbs_source_allowed),
        ("sbs_sutta_1", Upstream.sutta_allowed),
        ("sbs_example_1", Upstream.example_allowed),
        ("sbs_chant_pali_1", sbs_chant_pali_allowed),
        ("sbs_chant_eng_1", sbs_chant_english_allowed),
        ("sbs_chapter_1", sbs_chapter_allowed),
        ("sbs_source_2", sbs_source_allowed),
        ("sbs_sutta_2", Upstream.sutta_allowed),
        ("sbs_example_2", Upstream.example_allowed),
        ("sbs_chant_pali_2", sbs_chant_pali_allowed),
        ("sbs_chant_eng_2", sbs_chant_english_allowed),
        ("sbs_chapter_2", sbs_chapter_allowed),
        ("dhp_source", sbs_source_allowed),
        ("dhp_sutta", Upstream.sutta_allowed),
        ("dhp_example", Upstream.example_allowed),
        ("pat_source", sbs_source_allowed),
        ("pat_sutta", Upstream.sutta_allowed),
        ("pat_example", Upstream.example_allowed),
        ("vib_source", sbs_source_allowed),
        ("vib_sutta", Upstream.sutta_allowed),
        ("vib_example", Upstream.example_allowed),
        ("class_source", sbs_source_allowed),
        ("class_sutta", Upstream.sutta_allowed),
        ("class_example", Upstream.example_allowed),
        ("class_example_translation", sbs_translation_allowed),
        ("class_extra", extra_allowed),
        ("discourses_source", sbs_source_allowed),
        ("discourses_sutta", Upstream.sutta_allowed),
        ("discourses_example", Upstream.example_allowed),
        ("extra_source", sbs_source_allowed),
        ("extra_sutta", Upstream.sutta_allowed),
        ("extra_example", Upstream.example_allowed),
        ("sbs_notes", Upstream.notes_allowed),
    ]

    ru_data = [
        ("ru_meaning", sutta_number + ru_meaning_allowed),
        ("ru_meaning_lit", ru_meaning_allowed),
        ("ru_cognate", ru_meaning_allowed),
        ("ru_notes", ru_notes_allowed),
    ]

    roots_ru_data = [
        ("sanskrit_root_ru_meaning", root_meaning_ru_allowed),
        ("root_ru_meaning", root_meaning_ru_allowed),
    ]


def find_wrong_characters(
    rows: Iterable[tuple[int | str, int | str]], allowed: list[str]
) -> dict[str, list[int | str]]:
    """Return every character that is not allowed, with the rows it stands in."""
    pattern = re.compile(join_allowed(allowed))
    found: dict[str, list[int | str]] = defaultdict(list)
    for row, text in rows:
        for char in sorted(set(pattern.sub("", str(text)))):
            found[char].append(row)
    return found


def main() -> None:
    """Check every column and print what does not belong there."""
    pr.tic()
    pr.yellow_title("allowable characters in the SBS and Russian columns")
    db_session = get_db_session(ProjectPaths().dpd_db_path)

    for table, row, data in (
        (SBS, SBS.id, AllowableCharacters.sbs_data),
        (Russian, Russian.id, AllowableCharacters.ru_data),
        (DpdRoot, DpdRoot.root, AllowableCharacters.roots_ru_data),
    ):
        for column, allowed in data:
            pr.green_tmr(column)
            text = getattr(table, column)
            rows = db_session.query(row, text).filter(text != "")
            found = find_wrong_characters(rows, allowed)
            if not found:
                pr.yes("ok")
                continue
            pr.no(len(found))
            for char, places in found.items():
                first = ", ".join(str(place) for place in places[:100])
                more = ", ..." if len(places) > 100 else ""
                pr.amber(
                    f"{char!r} {unicode_char(char)} rows: {len(places)} ({first}{more})"
                )

    pr.toc()


if __name__ == "__main__":
    main()
