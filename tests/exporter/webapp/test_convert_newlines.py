"""Newline conversion must not merge the links of a word into one address."""

from db.models import DpdHeadword
from exporter.webapp.data_classes import HeadwordData


def test_links_stay_separate_while_notes_get_line_breaks() -> None:
    headword = DpdHeadword(
        link="https://one.example\nhttps://two.example", notes="first\nsecond"
    )

    converted = HeadwordData.convert_newlines(headword)

    assert converted.link_list == ["https://one.example", "https://two.example"]
    assert converted.notes == "first<br>second"
