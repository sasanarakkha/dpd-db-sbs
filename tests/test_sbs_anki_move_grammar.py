"""Tests for the grammar-subdeck routing of sbs_anki_move_grammar (map parsing, overrides)."""

from pathlib import Path

import pytest

from scripts.export.sbs_anki_move_grammar import (
    ABBREV_MODEL,
    MAP_PATH,
    Override,
    check_map_coverage,
    check_overrides,
    expected_subdeck,
    load_map,
    load_rows,
    target_subdeck,
)
from tools.paths_dps import DPSPaths

MAP = """# Map

| Subdeck | TSV | Lesson pages |
| --- | --- | --- |
| 22 | irr_base | class_22/4_irreg_base.md |
| 19 | samasa | class_19/1_comp.md |
| 08 | abs | class_8/2_abs_ger.md |

| Lesson page | Topic |
| --- | --- |
| class_8/3_fem.md | no TSV |

## Abbreviation cards

| Subdeck | TSV | Lesson pages |
| --- | --- | --- |
| 01 | abbrev | abbreviations |

## Row overrides

| Subdeck | TSV | Column | Value |
| --- | --- | --- | --- |
| 24 | irr_base | pattern | Passive Base |
| 27 | samasa | id | 55554 |
"""


def write_map(tmp_path: Path) -> Path:
    p = tmp_path / "map.md"
    p.write_text(MAP, encoding="utf-8")
    return p


def test_load_map_main_rows_and_overrides(tmp_path: Path) -> None:
    table, overrides = load_map(write_map(tmp_path))
    assert table == {"irr_base": 22, "samasa": 19, "abs": 8, "abbrev": 1}
    assert overrides == [
        Override(24, "irr_base", "pattern", "Passive Base"),
        Override(27, "samasa", "id", "55554"),
    ]


def test_override_beats_tsv_subdeck(tmp_path: Path) -> None:
    table, overrides = load_map(write_map(tmp_path))
    assert (
        target_subdeck("irr_base", {"pattern": "Passive Base"}, table, overrides) == 24
    )
    assert (
        target_subdeck("irr_base", {"pattern": "Present Base"}, table, overrides) == 22
    )
    assert target_subdeck("samasa", {"id": "55554"}, table, overrides) == 27
    assert target_subdeck("samasa", {"id": "55599"}, table, overrides) == 19
    assert target_subdeck("unknown_tsv", {}, table, overrides) is None


def test_check_overrides_flags_bad_rows(tmp_path: Path) -> None:
    (tmp_path / "irr_base.tsv").write_text(
        "id\texample\tpattern\n1\tx\tPassive Base\n2\ty\tPresent Base\n",
        encoding="utf-8",
    )
    rows, duplicates = load_rows(tmp_path)
    assert duplicates == []
    table = {"irr_base": 22}
    good = [Override(24, "irr_base", "pattern", "Passive Base")]
    assert check_overrides(good, rows, table) == []
    bad = [
        Override(24, "irr_base", "pattern", "Passiv Base"),  # typo: no such value
        Override(24, "irr_base", "kind", "x"),  # no such column
        Override(24, "nope", "id", "1"),  # TSV without main row
    ]
    assert len(check_overrides(bad, rows, table)) == 3


def test_load_rows_reports_ids_in_two_tsvs(tmp_path: Path) -> None:
    (tmp_path / "a.tsv").write_text("id\tx\n7\tone\n", encoding="utf-8")
    (tmp_path / "b.tsv").write_text("id\tx\n7\ttwo\n", encoding="utf-8")
    _, duplicates = load_rows(tmp_path)
    assert duplicates == ["7 in a and b"]


def test_specific_override_listed_first_beats_general_rule() -> None:
    table = {"samasa": 19}
    overrides = [
        Override(25, "samasa", "id", "55557"),
        Override(27, "samasa", "type", "derivatives"),
    ]
    taddhita = {"id": "55557", "type": "derivatives"}
    new_derivative = {"id": "55558", "type": "derivatives"}
    compound = {"id": "5500", "type": "compounds"}
    assert target_subdeck("samasa", taddhita, table, overrides) == 25
    assert target_subdeck("samasa", new_derivative, table, overrides) == 27
    assert target_subdeck("samasa", compound, table, overrides) == 19


def test_expected_subdeck_routes_by_id_and_model() -> None:
    table = {"irr_base": 22, "abbrev": 1}
    overrides = [Override(24, "irr_base", "pattern", "Passive Base")]
    rows = {
        1: ("irr_base", {"pattern": "Passive Base"}),
        2: ("irr_base", {"pattern": "Present Base"}),
    }
    assert expected_subdeck("1", "any model", rows, table, overrides) == 24
    assert expected_subdeck("2", "any model", rows, table, overrides) == 22
    assert expected_subdeck("999", ABBREV_MODEL, rows, table, overrides) == 1
    assert expected_subdeck("999", "other model", rows, table, overrides) is None
    assert expected_subdeck("abc", ABBREV_MODEL, rows, table, overrides) is None


def test_check_map_coverage_reports_both_directions() -> None:
    assert check_map_coverage({"a", "b"}, {"a": 1, "b": 2, "abbrev": 3}) == []
    problems = check_map_coverage(
        {"a", "orphan_tsv"}, {"a": 1, "orphan_row": 2, "abbrev": 3}
    )
    assert problems == [
        "TSV 'orphan_tsv' has no map row",
        "map row 'orphan_row' has no TSV file",
    ]


def test_real_map_matches_real_tsvs() -> None:
    if not MAP_PATH.exists():
        pytest.skip("grammar-tsv-map.md not available")
    table, overrides = load_map(MAP_PATH)
    grammar_dir = DPSPaths().pali_class_grammar_data_dir
    assert check_map_coverage({t.stem for t in grammar_dir.glob("*.tsv")}, table) == []
    rows, _ = load_rows(grammar_dir)
    assert check_overrides(overrides, rows, table) == []
