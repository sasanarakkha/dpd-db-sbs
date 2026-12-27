"""SBS example 2 is shown when chapter 2 is filled, whatever chapter 1 holds."""

import pytest

from db.models import SBS

EXAMPLE = "manopubbaṅgamā dhammā manoseṭṭhā manomayā"
OTHER_EXAMPLES = [
    "dhp_example",
    "pat_example",
    "vib_example",
    "class_example",
    "discourses_example",
]


def make_sbs(**fields: str) -> SBS:
    names = [
        "sbs_chapter_1",
        "sbs_chapter_2",
        "sbs_example_1",
        "sbs_example_2",
        *OTHER_EXAMPLES,
    ]
    return SBS(**{**dict.fromkeys(names, ""), **fields})


@pytest.mark.parametrize("name", ["needs_sbs_example_button", "needs_sbs_example"])
def test_example_2_needs_only_chapter_2(name: str) -> None:
    assert getattr(make_sbs(sbs_chapter_2="2", sbs_example_2=EXAMPLE), name) is True
    assert getattr(make_sbs(sbs_chapter_1="1", sbs_example_2=EXAMPLE), name) is False


@pytest.mark.parametrize("field", OTHER_EXAMPLES)
def test_other_example_is_a_duplicate_only_of_a_shown_example_2(field: str) -> None:
    shown = make_sbs(sbs_chapter_2="2", sbs_example_2=EXAMPLE, **{field: EXAMPLE})
    hidden = make_sbs(sbs_chapter_1="1", sbs_example_2=EXAMPLE, **{field: EXAMPLE})

    assert getattr(shown, f"needs_{field}") is False
    assert getattr(hidden, f"needs_{field}") is True
