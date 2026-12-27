"""The Russian grammar table translates grammar terms, never the Pāḷi headword."""

import pytest

from db.models import Lookup
from exporter.webapp.data_classes_ru import GrammarData


@pytest.mark.parametrize("headword", ["ve", "sandhi"])
def test_headword_that_is_also_an_abbreviation_stays_pali(headword: str) -> None:
    result = Lookup(lookup_key=headword)
    result.grammar_pack([(headword, "masc", "masc nom sg")])

    [(ru_headword, ru_pos, ru_components)] = GrammarData(result).ru_grammar

    assert ru_headword == headword
    assert ru_pos == "муж"
    assert ru_components[0] == "муж"
