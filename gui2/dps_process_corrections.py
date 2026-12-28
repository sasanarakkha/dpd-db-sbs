#!/usr/bin/env python3
"""Interactively review correction comments and remember the processed ones."""

import json
from pathlib import Path

from tools.paths_dps import DPSPaths
from tools.printer import printer as pr
from gui2.paths import Gui2Paths


def _normalize_id(id_value: object) -> int | None:
    if isinstance(id_value, bool):
        return None
    if isinstance(id_value, int):
        return id_value
    if isinstance(id_value, str):
        try:
            return int(id_value)
        except ValueError:
            return None
    return None


# A processed comment: the word's id and the text. One word can get several comments.
ProcessedComment = tuple[int, str]


def comment_of(item: dict, comment_key: str) -> ProcessedComment | None:
    """The id and comment of one entry, None without a usable id."""
    item_id = _normalize_id(item.get("id"))
    return None if item_id is None else (item_id, str(item.get(comment_key) or ""))


def load_processed(
    processed_file: Path, items: list[dict], comment_key: str
) -> set[ProcessedComment]:
    """The processed comments. The file used to hold bare ids: such an id stands for
    the comments its word has now, and the file is rewritten at once, so that a
    later comment on that word is seen as new."""
    if not processed_file.exists():
        return set()
    try:
        entries = json.loads(processed_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        pr.amber(f"Warning: {processed_file} is empty or invalid. Starting fresh.")
        return set()
    if not isinstance(entries, list):
        return set()

    processed: set[ProcessedComment] = set()
    bare_ids: set[int] = set()
    for entry in entries:
        if isinstance(entry, dict):
            if (comment := comment_of(entry, "comment")) is not None:
                processed.add(comment)
        elif (item_id := _normalize_id(entry)) is not None:
            bare_ids.add(item_id)

    if bare_ids:
        now = {comment_of(item, comment_key) for item in items if item.get(comment_key)}
        for item_id in bare_ids:
            known = {comment for comment in now if comment and comment[0] == item_id}
            processed |= known or {(item_id, "")}
        save_processed(processed_file, processed)
    return processed


def save_processed(processed_file: Path, processed: set[ProcessedComment]) -> bool:
    """Write the processed comments. A failed write keeps the old file."""
    # a list, not a dict: gui2/corrections_manager.py reads corrections_*.json
    entries = [
        {"id": item_id, "comment": comment} for item_id, comment in sorted(processed)
    ]
    temp_file = processed_file.with_name(f"{processed_file.name}.tmp")
    try:
        text = json.dumps(entries, indent=4, ensure_ascii=False)
        temp_file.write_text(text, encoding="utf-8")
        temp_file.replace(processed_file)
    except OSError as e:
        temp_file.unlink(missing_ok=True)
        pr.red(f"Error saving {processed_file}: {e}")
        return False
    return True


def main() -> None:
    dps_paths = DPSPaths()
    gui2_paths = Gui2Paths()

    input_file = gui2_paths.corrections_added_path
    processed_file = dps_paths.corrections_processed_json_path

    if not input_file.exists():
        pr.red(f"Error: {input_file} not found.")
        return

    try:
        with open(input_file, encoding="utf-8") as f:
            corrections = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        pr.red(f"Error loading {input_file}: {e}")
        return

    processed = load_processed(processed_file, corrections, "comment_add")

    all_with_comment_add = [item for item in corrections if item.get("comment_add")]
    total_with_comment_add = len(all_with_comment_add)

    to_process = [
        item
        for item in all_with_comment_add
        if comment_of(item, "comment_add") not in processed
    ]

    if not to_process:
        pr.white(
            f"No new corrections with 'comment_add' to process. (Total with comment_add: {total_with_comment_add})"
        )
        return

    pr.white(f"Total entries with 'comment_add': {total_with_comment_add}")
    pr.white(f"Remaining to process: {len(to_process)}\n")

    newly_processed = 0

    try:
        for i, item in enumerate(to_process):
            comment = comment_of(item, "comment_add")
            if comment is None:
                pr.amber(f"Warning: Skipping item at index {i} because it has no ID.")
                continue
            item_id = comment[0]

            pr.white("-" * 40)
            pr.white(
                f"Progress: {i + 1}/{len(to_process)} (Total with 'comment_add': {total_with_comment_add})"
            )

            pr.white(f"ID: {item_id}")
            pr.white(
                f"Lemma: {item.get('lemma_1')} (Proposed: {item.get('lemma_1_add')})"
            )
            pr.white(
                f"Meaning: {item.get('meaning_1')} (Proposed: {item.get('meaning_1_add')})"
            )
            pr.white(f"Comment: {item.get('comment')}")
            pr.white(f"Comment Add: {item.get('comment_add')}")

            other_diffs = []
            exclude_keys = [
                "id",
                "comment",
                "comment_add",
            ]

            for key_add, new_val in item.items():
                if key_add.endswith("_add"):
                    base_key = key_add[:-4]
                    if base_key in exclude_keys:
                        continue

                    original_val = item.get(base_key, "")

                    norm_new = new_val if new_val is not None else ""
                    norm_orig = original_val if original_val is not None else ""

                    if str(norm_new) != str(norm_orig):
                        other_diffs.append((base_key, original_val, new_val))

            if other_diffs:
                pr.cyan("--- OTHER DIFFERENCES ---")
                for base_key, original_val, new_val in other_diffs:
                    pr.white(f"{base_key:20}: {original_val}")
                    pr.white(f"{base_key + '_add':20}: {new_val}")
                    pr.white("")
            else:
                pr.white("No other data differences found.")

            pr.white("-" * 40)

            user_input = (
                input("Press Enter to mark as processed (or 'q' to quit): ")
                .strip()
                .lower()
            )

            if user_input == "q":
                break

            newly_processed += 1
            processed.add(comment)

    except KeyboardInterrupt:
        pr.amber("Interrupted by user.")

    if newly_processed:
        if save_processed(processed_file, processed):
            pr.green(
                f"Saved {newly_processed} newly processed IDs to {processed_file}."
            )
    else:
        pr.white("No IDs were marked as processed.")


if __name__ == "__main__":
    main()
