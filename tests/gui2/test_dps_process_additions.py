"""Tests DPS addition review filtering by reviewer comments."""

import json
from pathlib import Path
from types import SimpleNamespace

import gui2.dps_process_additions as process_additions


def test_main_shows_unprocessed_entries_with_comment(
    tmp_path, monkeypatch, capsys
) -> None:
    additions_path = tmp_path / "additions_added.json"
    processed_path = tmp_path / "addition_processed.json"

    additions = [
        {
            "id": 1,
            "lemma_1": "comment only",
            "lemma_1_add": "comment only",
            "meaning_1": "meaning",
            "meaning_1_add": "meaning",
            "comment": "review this item",
            "comment_add": "",
        },
        {
            "id": 2,
            "lemma_1": "comment add only",
            "lemma_1_add": "comment add only",
            "meaning_1": "meaning",
            "meaning_1_add": "meaning",
            "comment": "",
            "comment_add": "old filter would show this",
        },
        {
            "id": 3,
            "lemma_1": "processed comment",
            "lemma_1_add": "processed comment",
            "meaning_1": "meaning",
            "meaning_1_add": "meaning",
            "comment": "already processed",
            "comment_add": "",
        },
    ]
    additions_path.write_text(json.dumps(additions), encoding="utf-8")
    processed_path.write_text(json.dumps([3]), encoding="utf-8")

    monkeypatch.setattr(
        process_additions,
        "DPSPaths",
        lambda: SimpleNamespace(addition_processed_json_path=processed_path),
    )
    monkeypatch.setattr(
        process_additions,
        "Gui2Paths",
        lambda: SimpleNamespace(additions_added_path=additions_path),
    )
    monkeypatch.setattr("builtins.input", lambda _: "q")

    process_additions.main()

    output = capsys.readouterr().out
    assert "Total additions with 'comment': 2" in output
    assert "Remaining to process: 1" in output
    assert "ID: 1" in output
    assert "Comment: review this item" in output
    assert "ID: 2" not in output
    assert "ID: 3" not in output


def _setup(tmp_path, monkeypatch, additions: list[dict], processed: list) -> Path:
    additions_path = tmp_path / "additions_added.json"
    processed_path = tmp_path / "addition_processed.json"
    additions_path.write_text(json.dumps(additions), encoding="utf-8")
    processed_path.write_text(json.dumps(processed), encoding="utf-8")
    monkeypatch.setattr(
        process_additions,
        "DPSPaths",
        lambda: SimpleNamespace(addition_processed_json_path=processed_path),
    )
    monkeypatch.setattr(
        process_additions,
        "Gui2Paths",
        lambda: SimpleNamespace(additions_added_path=additions_path),
    )
    monkeypatch.setattr("builtins.input", lambda _: "")
    return processed_path


def test_number_and_text_ids_are_saved_together(tmp_path, monkeypatch) -> None:
    additions = [
        {"id": 2, "comment": "done before"},
        {"id": "90442", "comment": "text id"},
        {"id": 7, "comment": "number id"},
    ]
    processed_path = _setup(tmp_path, monkeypatch, additions, [2])

    process_additions.main()

    assert json.loads(processed_path.read_text(encoding="utf-8")) == [
        {"id": 2, "comment": "done before"},
        {"id": 7, "comment": "number id"},
        {"id": 90442, "comment": "text id"},
    ]
    assert list(tmp_path.glob("*.tmp")) == []


def test_a_second_comment_on_a_processed_word_is_shown(
    tmp_path, monkeypatch, capsys
) -> None:
    first = {"id": 2, "comment": "first"}
    # bare ids are from before comments were remembered; 5 has no comment now
    processed_path = _setup(tmp_path, monkeypatch, [first], [2, 5])
    process_additions.main()
    assert "Comment: first" not in capsys.readouterr().out
    assert json.loads(processed_path.read_text(encoding="utf-8")) == [
        {"id": 2, "comment": "first"},
        {"id": 5, "comment": ""},
    ]

    additions_path = tmp_path / "additions_added.json"
    second = {"id": 2, "comment": "second"}
    additions_path.write_text(json.dumps([first, second]), encoding="utf-8")
    process_additions.main()
    output = capsys.readouterr().out
    assert "Comment: second" in output
    assert "Comment: first" not in output

    process_additions.main()
    assert "No new additions" in capsys.readouterr().out


def test_a_failed_write_keeps_the_old_processed_file(tmp_path, monkeypatch) -> None:
    processed_path = _setup(tmp_path, monkeypatch, [{"id": 7, "comment": "x"}], [2])
    before = processed_path.read_bytes()

    def fail(*_args: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(Path, "replace", fail)

    process_additions.main()

    assert processed_path.read_bytes() == before
    assert list(tmp_path.glob("*.tmp")) == []
