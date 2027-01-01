"""The apkg export and the template export must end with exit code 1 on failure, with a mock collection."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from scripts.export import sbs_anki_apkg, sbs_anki_templates


def test_apkg_collection_does_not_open(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sbs_anki_apkg, "get_anki_collection", lambda: None)

    with pytest.raises(SystemExit) as error:
        sbs_anki_apkg.main(output_dir=str(tmp_path))

    assert error.value.code == 1


def test_apkg_missing_deck_exports_the_others_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    decks = sbs_anki_apkg.DECKS
    col = MagicMock()
    # the first deck is missing, so every export comes after it
    col.decks.all.return_value = [
        {"name": deck.deck_name, "id": number}
        for number, deck in enumerate(decks[1:], start=1)
    ]
    exporter = MagicMock()
    monkeypatch.setattr(sbs_anki_apkg, "get_anki_collection", lambda: col)
    monkeypatch.setattr("anki.exporting.AnkiPackageExporter", lambda _col: exporter)

    with pytest.raises(SystemExit) as error:
        sbs_anki_apkg.main(output_dir=str(tmp_path))

    assert error.value.code == 1
    assert [call.args[0] for call in exporter.exportInto.call_args_list] == [
        str(tmp_path / f"{deck.slug}.apkg") for deck in decks[1:]
    ]
    col.close.assert_called_once()


def test_apkg_all_decks_found_ends_normally(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    col = MagicMock()
    col.decks.all.return_value = [
        {"name": deck.deck_name, "id": number}
        for number, deck in enumerate(sbs_anki_apkg.DECKS, start=1)
    ]
    monkeypatch.setattr(sbs_anki_apkg, "get_anki_collection", lambda: col)
    monkeypatch.setattr("anki.exporting.AnkiPackageExporter", lambda _col: MagicMock())

    sbs_anki_apkg.main(output_dir=str(tmp_path))


def test_templates_collection_does_not_open(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sbs_anki_templates, "get_anki_collection", lambda: None)

    with pytest.raises(SystemExit) as error:
        sbs_anki_templates.main(tmp_path)

    assert error.value.code == 1
