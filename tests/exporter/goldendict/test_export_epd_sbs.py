"""Tests for the SBS English to Pāḷi export with optional Russian and Tamil lines."""

import json

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from db.models import Base, Lookup
from exporter.goldendict.data_classes_dps import EpdData
from exporter.goldendict.export_epd_sbs import generate_epd_html
from exporter.jinja2_env import get_jinja2_env
from tools.paths_dps import DPSPaths
from tools.utils import squash_whitespaces


def _packed(lemma: str) -> str:
    return json.dumps([[lemma, "noun", "meaning"]], ensure_ascii=False)


def _session(rows: list[Lookup]) -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = Session(engine)
    session.add_all(rows)
    session.commit()
    return session


def _three_words() -> Session:
    return _session(
        [
            Lookup(lookup_key="alpha", epd=_packed("en1")),
            Lookup(
                lookup_key="beta",
                epd=_packed("en2"),
                rpd=_packed("ru2"),
                tpd=_packed("ta2"),
            ),
            Lookup(lookup_key="gamma", tpd=_packed("ta3")),
        ]
    )


def _header() -> str:
    """The header as it is built for every entry."""

    class _Entry:
        lookup_key = "x"
        epd_unpack: list = []

    env = get_jinja2_env("exporter/goldendict/sbs_templates")
    return squash_whitespaces(EpdData(_Entry(), DPSPaths(), env).header)  # type: ignore[arg-type]


def test_english_only_when_both_flags_are_off() -> None:
    entries, _ = generate_epd_html(_three_words(), DPSPaths())
    assert [e.word for e in entries] == ["alpha", "beta"]
    assert "en2" in entries[1].definition_html
    assert "ru2" not in entries[1].definition_html
    assert "ta2" not in entries[1].definition_html
    assert entries[0].synonyms == []
    assert entries[0].definition_plain == ""


def test_lines_stand_in_the_order_english_russian_tamil() -> None:
    entries, _ = generate_epd_html(_three_words(), DPSPaths(), True, True)
    assert [e.word for e in entries] == ["alpha", "beta", "gamma"]
    html = entries[1].definition_html
    assert html.index("en2") < html.index("ru2") < html.index("ta2")
    assert html.count("<br>") == 2
    assert "<b class=epd>ta3</b> noun. meaning" in entries[2].definition_html


def test_every_entry_starts_with_the_header() -> None:
    entries, _ = generate_epd_html(_three_words(), DPSPaths(), True, True)
    header = _header()
    assert header
    assert all(e.definition_html.startswith(header) for e in entries)


def test_empty_lookup() -> None:
    entries, sizes = generate_epd_html(_session([]), DPSPaths(), True, True)
    assert entries == []
    assert sizes["epd"] == 0
    assert sizes["epd_header"] == 0


def test_sizes() -> None:
    entries, sizes = generate_epd_html(_three_words(), DPSPaths(), True, True)
    assert sizes["epd"] == sum(len(e.definition_html) for e in entries)
    assert sizes["epd_header"] == len(_header()) * len(entries)


def test_russian_flag_alone() -> None:
    entries, _ = generate_epd_html(_three_words(), DPSPaths(), show_ru_data=True)
    assert [e.word for e in entries] == ["alpha", "beta"]
    assert "ru2" in entries[1].definition_html
    assert "ta2" not in entries[1].definition_html


def test_tamil_flag_alone() -> None:
    entries, _ = generate_epd_html(_three_words(), DPSPaths(), show_ta_data=True)
    assert [e.word for e in entries] == ["alpha", "beta", "gamma"]
    assert "ta2" in entries[1].definition_html
    assert "ru2" not in entries[1].definition_html
