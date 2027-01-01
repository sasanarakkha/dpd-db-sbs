"""Tests for the Russian GoldenDict root export."""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from db.models import Base, DpdRoot, FamilyRoot
from exporter.goldendict.export_roots_ru import generate_root_html
from tools.goldendict_exporter import DictEntry
from tools.paths import ProjectPaths
from tools.paths_ru import RuPaths
from tools.utils import RenderedSizes


def _run() -> tuple[list[DictEntry], RenderedSizes]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = Session(engine)
    session.add_all(
        [
            DpdRoot(root="√saṃ 1", root_meaning="first"),
            DpdRoot(root="√gam", root_meaning="second"),
            FamilyRoot(
                root_family_key="√saṃ 1 √saṃ", root_key="√saṃ 1", root_family="√saṃ"
            ),
            FamilyRoot(
                root_family_key="√saṃ 1 pa √saṃ",
                root_key="√saṃ 1",
                root_family="pa √saṃ",
            ),
        ]
    )
    session.commit()
    return generate_root_html(session, ProjectPaths(), {"√saṃ 1": 3}, RuPaths())


def test_entries_and_synonyms() -> None:
    entries, _ = _run()
    assert [e.word for e in entries] == ["√saṃ 1", "√gam"]
    assert set(entries[0].synonyms) == {
        "√saṃ", "√saṁ", "√saŋ", "saṃ", "saṁ", "saŋ",
        "saṃ 1", "saṁ 1", "saŋ 1",
        "pa √saṃ", "pa √saṁ", "pa √saŋ", "pa saṃ", "pa saṁ", "pa saŋ",
    }  # fmt: skip
    assert set(entries[1].synonyms) == {"√gam", "gam"}
    assert "ru_root_family_pa_√saṃ" in entries[0].definition_html
    assert "rootdata_ru_gam" in entries[1].definition_html
    assert "ru_root_family" not in entries[1].definition_html
    assert all(e.definition_plain == "" for e in entries)


def test_sizes() -> None:
    entries, sizes = _run()
    assert sizes["root_definition"] == sum(len(e.definition_html) for e in entries)
    assert sizes["root_synonyms"] == sum(len(str(set(e.synonyms))) for e in entries)


def test_no_roots() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    entries, sizes = generate_root_html(Session(engine), ProjectPaths(), {}, RuPaths())
    assert entries == []
    assert sizes["root_definition"] == 0
    assert sizes["root_synonyms"] == 0
