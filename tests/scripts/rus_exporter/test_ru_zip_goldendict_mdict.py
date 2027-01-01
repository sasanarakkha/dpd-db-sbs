"""Tests for the zipping of the exported RU-DPD GoldenDict folders and MDict files."""

from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock
from zipfile import ZipFile

import pytest

from scripts.rus_exporter import ru_zip_goldendict_mdict as script

FOLDERS = {
    "dpd_goldendict_dir": "ru-dpd",
    "dpd_grammar_goldendict_dir": "ru-dpd-grammar",
    "dpd_deconstructor_goldendict_dir": "ru-dpd-deconstructor",
    "dpd_deconstructor_goldendict_dir2": "ru-dpd-deconstructor2",
    "dpd_variants_goldendict_dir": "dpd-variants",
}
MDICT_FILES = [
    "dpd_mdx_path",
    "dpd_mdd_path",
    "dpd_deconstructor_mdx_path",
    "dpd_deconstructor_mdd_path",
    "dpd_grammar_mdx_path",
    "dpd_grammar_mdd_path",
    "dpd_variants_mdx_path",
    "dpd_variants_mdd_path",
]


@pytest.fixture
def printer(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    mock = MagicMock()
    monkeypatch.setattr(script, "pr", mock)
    return mock


def _messages(printer: MagicMock) -> str:
    return "\n".join(str(call.args[0]) for call in printer.red.call_args_list)


def _goldendict_paths(tmp_path: Path, skip: str = "") -> Any:
    paths = SimpleNamespace(dpd_goldendict_zip_path=tmp_path / "gd.zip")
    for attribute, name in FOLDERS.items():
        folder = tmp_path / name
        setattr(paths, attribute, folder)
        if attribute != skip:
            folder.mkdir()
            (folder / f"{name}.ifo").write_text(name, encoding="utf-8")
    return paths


def _mdict_paths(tmp_path: Path, skip: str = "") -> Any:
    paths = SimpleNamespace(dpd_mdict_zip_path=tmp_path / "mdict.zip")
    for attribute in MDICT_FILES:
        file = tmp_path / "out" / f"{attribute}.bin"
        file.parent.mkdir(exist_ok=True)
        setattr(paths, attribute, file)
        if attribute != skip:
            file.write_text(attribute, encoding="utf-8")
    return paths


def test_goldendict_zip_holds_each_file_below_its_dictionary(
    tmp_path: Path, printer: MagicMock
) -> None:
    paths = _goldendict_paths(tmp_path)
    script.zip_goldendict(paths)
    with ZipFile(paths.dpd_goldendict_zip_path) as archive:
        assert sorted(archive.namelist()) == sorted(
            f"{name}/{name}.ifo" for name in FOLDERS.values()
        )


def test_goldendict_zip_keeps_files_in_subfolders(
    tmp_path: Path, printer: MagicMock
) -> None:
    """The StarDict export writes css, js and fonts into the subfolder res/."""
    paths = _goldendict_paths(tmp_path)
    res = paths.dpd_goldendict_dir / "res"
    res.mkdir()
    (res / "dpd.css").write_text("css", encoding="utf-8")
    script.zip_goldendict(paths)
    with ZipFile(paths.dpd_goldendict_zip_path) as archive:
        assert "ru-dpd/res/dpd.css" in archive.namelist()


@pytest.mark.parametrize("missing", list(FOLDERS))
def test_goldendict_missing_folder_writes_no_zip(
    tmp_path: Path, printer: MagicMock, missing: str
) -> None:
    paths = _goldendict_paths(tmp_path, skip=missing)
    script.zip_goldendict(paths)
    assert not paths.dpd_goldendict_zip_path.exists()
    printer.no.assert_called_once_with("error")
    assert str(getattr(paths, missing)) in _messages(printer)


def test_mdict_zip_holds_the_files_without_folders(
    tmp_path: Path, printer: MagicMock
) -> None:
    paths = _mdict_paths(tmp_path)
    script.zip_mdict(paths)
    with ZipFile(paths.dpd_mdict_zip_path) as archive:
        assert sorted(archive.namelist()) == sorted(f"{a}.bin" for a in MDICT_FILES)
        assert archive.read("dpd_mdx_path.bin") == b"dpd_mdx_path"


def test_mdict_missing_file_writes_no_zip(tmp_path: Path, printer: MagicMock) -> None:
    paths = _mdict_paths(tmp_path, skip="dpd_grammar_mdd_path")
    script.zip_mdict(paths)
    assert not paths.dpd_mdict_zip_path.exists()
    printer.no.assert_called_once_with("error")
    assert str(paths.dpd_grammar_mdd_path) in _messages(printer)


def test_main_zips_both(monkeypatch: pytest.MonkeyPatch, printer: MagicMock) -> None:
    calls: list[str] = []
    monkeypatch.setattr(script, "RuPaths", lambda: "paths")
    monkeypatch.setattr(script, "zip_goldendict", lambda p: calls.append(f"gd {p}"))
    monkeypatch.setattr(script, "zip_mdict", lambda p: calls.append(f"mdict {p}"))
    script.main()
    assert calls == ["gd paths", "mdict paths"]
