"""Tests for the safe TSV read, write and id remap used by the fork's scripts."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from tools.fork_tsv import read_tsv, remap_ids, write_tsv

MULTI_LINE = "first line  \n  second line  "


def test_write_then_read_returns_the_same_rows(tmp_path: Path) -> None:
    path = tmp_path / "a.tsv"
    rows = [["id", "text"], ["1", MULTI_LINE], ["2", 'quote " and\ttab']]
    write_tsv(path, rows)
    assert read_tsv(path) == rows
    assert path.read_bytes().startswith(b'"id"\t"text"\r\n')


def test_write_that_fails_halfway_keeps_the_old_file(tmp_path: Path) -> None:
    path = tmp_path / "a.tsv"
    write_tsv(path, [["id"], ["1"]])
    before = path.read_bytes()

    def rows() -> Iterator[list[str]]:
        yield ["id"]
        raise RuntimeError("stopped")

    with pytest.raises(RuntimeError):
        write_tsv(path, rows())

    assert path.read_bytes() == before
    assert list(tmp_path.iterdir()) == [path]


def test_remap_changes_only_the_id_cells(tmp_path: Path) -> None:
    path = tmp_path / "a.tsv"
    write_tsv(path, [["id", "text"], ["7", MULTI_LINE], ["9", "DHP7"]])
    expected = path.read_bytes().replace(b'"7"\t', b'"700"\t')

    assert remap_ids(path, {"7": 700}) == 1
    assert path.read_bytes() == expected


def test_remap_without_a_match_does_not_write(tmp_path: Path) -> None:
    path = tmp_path / "a.tsv"
    path.write_bytes(b"id\ttext\n1\tx\n")

    assert remap_ids(path, {"7": 700}) == 0
    assert path.read_bytes() == b"id\ttext\n1\tx\n"
