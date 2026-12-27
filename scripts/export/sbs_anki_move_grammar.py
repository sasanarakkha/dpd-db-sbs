#!/usr/bin/env python3

"""Move cards in the parent "Grammar Pali Class" deck into their numbered subdecks.

The target subdeck comes from the grammar TSV that holds the card's id, unless a
row override applies (both read from dpd-pali-courses kamma/edits/grammar-tsv-map.md,
the only routing source).
Run after sbs_anki_updater.py, with Anki Desktop closed. Use --dry-run to preview.
"""

import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

# isort: off
# anki.collection must be imported before anki.cards (circular import).
from anki.collection import Collection
from anki.cards import CardId

# isort: on

from scripts.export.sbs_anki_updater import backup_anki_db
from tools.configger import config_read
from tools.paths_dps import DPSPaths
from tools.printer import printer as pr

PARENT = "Grammar Pali Class"
ABBREV_MODEL = "pali class abbrev"

# The only routing source: TSV name -> subdeck number (+ row overrides), read from this map.
MAP_PATH = Path.home() / "Documents/dpd-pali-courses/kamma/edits/grammar-tsv-map.md"
ABBREV_KEY = "abbrev"  # pseudo-TSV row in the map for cards whose id is in no TSV
ROW_RE = re.compile(r"^\|\s*(\d+)\s*\|\s*([A-Za-z0-9_]+)\s*\|")
OVERRIDE_HEADER = ["Subdeck", "TSV", "Column", "Value"]


class Override(NamedTuple):
    num: int
    tsv: str
    column: str
    value: str


def split_cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def load_map(map_path: Path) -> tuple[dict[str, int], list[Override]]:
    """Read the map: TSV name -> subdeck number, and the row overrides.

    Main rows: `| NN | tsv | ... |`. Override rows sit under the header
    `| Subdeck | TSV | Column | Value |` and send the rows of that TSV whose column
    equals value to a different subdeck (first matching override wins).
    """
    table: dict[str, int] = {}
    overrides: list[Override] = []
    in_overrides = False
    for line in map_path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            in_overrides = False
            continue
        cells = split_cells(line)
        if cells[:4] == OVERRIDE_HEADER:
            in_overrides = True
            continue
        if in_overrides:
            if len(cells) >= 4 and cells[0].isdigit():
                overrides.append(Override(int(cells[0]), cells[1], cells[2], cells[3]))
            continue
        m = ROW_RE.match(line)
        if m:
            name, num = m.group(2), int(m.group(1))
            if name in table and table[name] != num:
                raise ValueError(f"{name} has two subdecks in {map_path.name}")
            table[name] = num
    return table, overrides


def load_rows(
    grammar_dir: Path,
) -> tuple[dict[int, tuple[str, dict[str, str]]], list[str]]:
    """Map every TSV id to (TSV name, row as a column dict); also return duplicate ids."""
    rows: dict[int, tuple[str, dict[str, str]]] = {}
    duplicates: list[str] = []
    for tsv in sorted(grammar_dir.glob("*.tsv")):
        with tsv.open(encoding="utf-8", newline="") as f:
            reader = csv.reader(f, delimiter="\t")
            header = next(reader, [])
            for row in reader:
                if row and row[0].strip().isdigit():
                    n = int(row[0])
                    if n in rows and rows[n][0] != tsv.stem:
                        duplicates.append(f"{n} in {rows[n][0]} and {tsv.stem}")
                    rows[n] = (tsv.stem, dict(zip(header, row)))
    return rows, duplicates


def target_subdeck(
    tsv: str,
    row: dict[str, str],
    tsv_subdeck: dict[str, int],
    overrides: list[Override],
) -> int | None:
    """Subdeck number for a row: first matching override, else its TSV's subdeck."""
    for o in overrides:
        if o.tsv == tsv and row.get(o.column, "").strip() == o.value:
            return o.num
    return tsv_subdeck.get(tsv)


def check_overrides(
    overrides: list[Override],
    rows: dict[int, tuple[str, dict[str, str]]],
    tsv_subdeck: dict[str, int],
) -> list[str]:
    """Problems in the override table: unknown TSV or column, or a value no row has."""
    problems: list[str] = []
    columns: dict[str, set[str]] = {}
    values: set[tuple[str, str, str]] = set()
    for tsv, row in rows.values():
        columns.setdefault(tsv, set()).update(row)
        values.update((tsv, col, val.strip()) for col, val in row.items())
    for o in overrides:
        if o.tsv not in tsv_subdeck:
            problems.append(f"override: TSV '{o.tsv}' has no main row")
        elif o.column not in columns.get(o.tsv, set()):
            problems.append(f"override: '{o.tsv}' has no column '{o.column}'")
        elif (o.tsv, o.column, o.value) not in values:
            problems.append(f"override: no '{o.tsv}' row has {o.column}={o.value}")
    return problems


def find_subdecks(col: Collection) -> dict[int, tuple[int, str]]:
    """Map subdeck number -> (deck id, deck name), matched by the 'NN.' prefix."""
    found: dict[int, tuple[int, str]] = {}
    for d in col.decks.all():
        name = d["name"]
        if not name.startswith(PARENT + "::"):
            continue
        tail = name.split("::", 1)[1]
        prefix = tail.split(".", 1)[0]
        if prefix.isdigit() and "::" not in tail:
            found[int(prefix)] = (d["id"], name)
    return found


def expected_subdeck(
    raw_id: str,
    model_name: str,
    id_rows: dict[int, tuple[str, dict[str, str]]],
    tsv_subdeck: dict[str, int],
    overrides: list[Override],
) -> int | None:
    """Subdeck number a card belongs in, or None when the map does not place it.

    An id in a TSV goes where target_subdeck says; a numeric id in no TSV goes to the
    abbrev subdeck only for abbreviation cards (they come from the abbreviations list).
    """
    if not raw_id.isdigit():
        return None
    if int(raw_id) in id_rows:
        tsv, row = id_rows[int(raw_id)]
        return target_subdeck(tsv, row, tsv_subdeck, overrides)
    if model_name == ABBREV_MODEL:
        return tsv_subdeck.get(ABBREV_KEY)
    return None


def check_map_coverage(tsv_names: set[str], tsv_subdeck: dict[str, int]) -> list[str]:
    """Problems: a TSV file with no map row, or a map row (except abbrev) with no TSV."""
    problems = [
        f"TSV '{n}' has no map row" for n in sorted(tsv_names - set(tsv_subdeck))
    ]
    problems += [
        f"map row '{n}' has no TSV file"
        for n in sorted(set(tsv_subdeck) - tsv_names - {ABBREV_KEY})
    ]
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="report only")
    parser.add_argument(
        "--move-existing",
        action="store_true",
        help="also move cards that sit in the wrong subdeck",
    )
    parser.add_argument(
        "--collection", help="path to a collection copy (default: config db_path_sbs)"
    )
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="skip the backup (the caller has just made one)",
    )
    args = parser.parse_args()

    if not MAP_PATH.exists():
        pr.red(f"map not found: {MAP_PATH}")
        return 1
    tsv_subdeck, overrides = load_map(MAP_PATH)
    if ABBREV_KEY not in tsv_subdeck:
        pr.red(f"no '{ABBREV_KEY}' row in {MAP_PATH.name}")
        return 1

    grammar_dir = DPSPaths().pali_class_grammar_data_dir
    id_rows, duplicates = load_rows(grammar_dir)
    if duplicates:
        pr.no(f"{len(duplicates)} ids in more than one TSV")
        for item in duplicates:
            pr.amber(item)
        return 1
    bad_overrides = check_overrides(overrides, id_rows, tsv_subdeck)
    if bad_overrides:
        pr.no(f"{len(bad_overrides)} bad overrides in {MAP_PATH.name}")
        for item in bad_overrides:
            pr.amber(item)
        return 1
    uncovered = check_map_coverage(
        {t.stem for t in grammar_dir.glob("*.tsv")}, tsv_subdeck
    )
    if uncovered:
        pr.no(f"{len(uncovered)} map/TSV mismatches in {MAP_PATH.name}")
        for item in uncovered:
            pr.amber(item)
        return 1

    db_path = args.collection or config_read("anki", "db_path_sbs")
    if not db_path:
        pr.red("db_path_sbs not found in config.ini")
        return 1

    needs_backup = not (args.collection or args.dry_run or args.no_backup)
    if needs_backup and not backup_anki_db():
        return 1

    pr.green_tmr("open anki collection")
    col = Collection(db_path)
    pr.yes("ok")

    try:
        subdecks = find_subdecks(col)
        needed = set(tsv_subdeck.values()) | {o.num for o in overrides}
        missing = sorted(n for n in needed if n not in subdecks)
        if missing:
            pr.no(f"subdecks not found: {missing}")
            return 1

        to_move: dict[int, list[CardId]] = defaultdict(list)  # deck id -> card ids
        notes_moved: dict[int, set[int]] = defaultdict(set)  # subdeck no -> note ids
        problems: set[str] = set()
        mismatches: dict[int, str] = {}  # note id -> report line

        pr.green_tmr("scan parent deck")
        card_ids = col.find_cards(f'"deck:{PARENT}" -"deck:{PARENT}::*"')
        for cid in card_ids:
            card = col.get_card(cid)
            note = card.note()
            raw = note["id"].strip() if "id" in note.keys() else ""
            nt = note.note_type()
            num = expected_subdeck(
                raw,
                nt["name"] if nt is not None else "",
                id_rows,
                tsv_subdeck,
                overrides,
            )
            if num is None:
                if raw.isdigit() and int(raw) in id_rows:
                    tsv = id_rows[int(raw)][0]
                    problems.add(
                        f"id {raw}: TSV '{tsv}' has no subdeck, left in parent"
                    )
                else:
                    problems.add(f"id '{raw}' is in no TSV, left in parent deck")
                continue
            to_move[subdecks[num][0]].append(cid)
            notes_moved[num].add(note.id)
        pr.yes(len(card_ids))

        pr.green_tmr("scan subdecks")
        sub_ids = col.find_cards(f'"deck:{PARENT}::*"')
        for cid in sub_ids:
            card = col.get_card(cid)
            note = card.note()
            raw = note["id"].strip() if "id" in note.keys() else ""
            nt = note.note_type()
            num = expected_subdeck(
                raw,
                nt["name"] if nt is not None else "",
                id_rows,
                tsv_subdeck,
                overrides,
            )
            current = col.decks.name(card.did)
            if num is None:
                problems.add(
                    f"id '{raw}': in {current}, map places it nowhere, not moved"
                )
                continue
            target_id, target_name = subdecks[num]
            if card.did == target_id:
                continue
            mismatches[note.id] = f"id {raw}: in {current}, map says {target_name}"
            if args.move_existing:
                to_move[target_id].append(cid)
                notes_moved[num].add(note.id)
        pr.yes(len(sub_ids))

        unresolved = bool(problems)
        if mismatches and not args.move_existing:
            unresolved = True
            pr.no(f"{len(mismatches)} notes in the wrong subdeck")
            for item in sorted(mismatches.values()):
                pr.amber(item)
            pr.amber("rerun with --move-existing to move them")

        total = sum(len(v) for v in to_move.values())
        pr.green_tmr("plan moves (dry run)" if args.dry_run else "move cards")
        summary = [
            f"{subdecks[num][1]}: {len(notes_moved[num])} notes, "
            f"{len(to_move[subdecks[num][0]])} cards"
            for num in sorted(notes_moved)
        ]
        if not args.dry_run and total:
            for target_id, ids in to_move.items():
                col.set_deck(ids, target_id)
        pr.yes(total)
        for line in summary:
            pr.white(line)

        if problems:
            pr.no(f"{len(problems)} problems")
            for item in sorted(problems):
                pr.amber(item)
        return 1 if unresolved else 0
    finally:
        col.close()


if __name__ == "__main__":
    sys.exit(main())
