"""Tests for SBS Anki fail-closed behavior: bad sources and failed backups."""

from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from db.models import SBS, DpdHeadword
from scripts.export import sbs_anki_updater
from scripts.export.sbs_anki_deck_config import GRAMMAR_CSV_MODELS

MODULE = "scripts.export.sbs_anki_updater"
PATIMOKKHA_DECK = "Pali Patimokkha Word By Word"


def write_csvs(csv_dir: Path) -> None:
    """Write a minimal two-row file for every CSV the updater needs."""
    paths = [
        csv_dir / "pali_class" / "common_roots.csv",
        csv_dir / "anki_patimokkha.csv",
        *(csv_dir / "pali_class" / "grammar" / name for name in GRAMMAR_CSV_MODELS),
    ]
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("key\tother\na\t1\nb\t2\n", encoding="utf-8")


def headword(with_sbs: bool = True) -> DpdHeadword:
    word = DpdHeadword()
    word.id = 1
    word.lemma_1 = "a"
    word.sbs = SBS() if with_sbs else None
    return word


@contextmanager
def pipeline(
    csv_dir: Path, words: list[DpdHeadword]
) -> Generator[tuple[MagicMock, MagicMock]]:
    """Patch the database and CSV folder; yield the backup and collection setup mocks."""
    db_session = MagicMock()
    db_session.query.return_value.options.return_value.all.return_value = words

    with (
        patch(f"{MODULE}.get_db_session", return_value=db_session),
        patch(f"{MODULE}.recalculate_all_sbs_indices"),
        patch(
            f"{MODULE}.DPSPaths",
            return_value=SimpleNamespace(anki_csvs_dir=csv_dir),
        ),
        patch(f"{MODULE}.backup_anki_db", return_value=True) as backup,
        patch(
            f"{MODULE}.setup_anki_updater",
            return_value=(None, None, None, None, None),
        ) as setup_anki,
    ):
        yield backup, setup_anki


def assert_stops_untouched(csv_dir: Path, words: list[DpdHeadword]) -> None:
    with pipeline(csv_dir, words) as (backup, setup_anki):
        assert sbs_anki_updater.run_pipeline() is False
    backup.assert_not_called()
    setup_anki.assert_not_called()


def test_backup_anki_db_returns_false_when_copy_fails(tmp_path: Path) -> None:
    """Backup failure should be reported to the caller."""
    with (
        patch(
            f"{MODULE}.config_read",
            side_effect=["/missing/collection.anki2", str(tmp_path / "backup")],
        ),
        patch(
            f"{MODULE}.shutil.copy2",
            side_effect=FileNotFoundError("missing collection"),
        ),
    ):
        assert sbs_anki_updater.backup_anki_db() is False


def test_run_pipeline_aborts_before_collection_update_when_backup_fails(
    tmp_path: Path,
) -> None:
    """The updater must not open or mutate the collection after backup failure."""
    write_csvs(tmp_path)
    with pipeline(tmp_path, [headword()]) as (backup, setup_anki):
        backup.return_value = False
        assert sbs_anki_updater.run_pipeline() is False

    backup.assert_called_once()
    setup_anki.assert_not_called()


@pytest.mark.parametrize(
    "name",
    [
        "pali_class/common_roots.csv",
        "anki_patimokkha.csv",
        *(f"pali_class/grammar/{name}" for name in GRAMMAR_CSV_MODELS),
    ],
)
def test_missing_csv_stops_before_backup(tmp_path: Path, name: str) -> None:
    write_csvs(tmp_path)
    (tmp_path / name).unlink()
    assert_stops_untouched(tmp_path, [headword()])


def test_header_only_csv_stops_before_backup(tmp_path: Path) -> None:
    write_csvs(tmp_path)
    (tmp_path / "anki_patimokkha.csv").write_text("key\tother\n", encoding="utf-8")
    assert_stops_untouched(tmp_path, [headword()])


def test_no_sbs_data_stops_before_backup(tmp_path: Path) -> None:
    write_csvs(tmp_path)
    assert_stops_untouched(tmp_path, [headword(with_sbs=False)])


def test_all_problems_are_listed_together(tmp_path: Path) -> None:
    write_csvs(tmp_path)
    (tmp_path / "anki_patimokkha.csv").unlink()
    (tmp_path / "pali_class" / "common_roots.csv").unlink()
    with (
        pipeline(tmp_path, [headword(with_sbs=False)]),
        patch(f"{MODULE}.pr") as printer,
    ):
        sbs_anki_updater.run_pipeline()

    listed = " ".join(str(call.args[0]) for call in printer.amber.call_args_list)
    assert "anki_patimokkha.csv" in listed
    assert "common_roots.csv" in listed
    assert "SBS" in listed


def test_complete_csv_with_one_row_removed_deletes_one_note(tmp_path: Path) -> None:
    write_csvs(tmp_path)
    (tmp_path / "anki_patimokkha.csv").write_text("key\tother\na\t1\n", "utf-8")
    notes = {key: MagicMock(id=i, fields=[key]) for i, key in enumerate("ab")}
    all_data = [{"deck": PATIMOKKHA_DECK, "note": note} for note in notes.values()]
    col = MagicMock()
    deck_names = [d.deck_name for d in sbs_anki_updater.DECKS]
    deck_dict = {name: i for i, name in enumerate(deck_names)}

    with (
        pipeline(tmp_path, [headword()]) as (_, setup_anki),
        patch(f"{MODULE}.reorder_all_decks"),
    ):
        setup_anki.return_value = (col, {}, all_data, deck_dict, {})
        assert sbs_anki_updater.run_pipeline() is True

    col.remove_notes.assert_called_once_with([notes["b"].id])


def test_main_exits_with_1_when_pipeline_fails() -> None:
    with (
        patch(f"{MODULE}.run_pipeline", return_value=False),
        pytest.raises(SystemExit) as error,
    ):
        sbs_anki_updater.main()

    assert error.value.code == 1
