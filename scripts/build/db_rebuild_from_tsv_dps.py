#!/usr/bin/env python3

"""Adding to existing db newly made Russian, Tamil, and SBS tables and modify data in existing Root table, read data from files in backup_tsv folder."""

import argparse
import csv
import os
import sys
from collections.abc import Iterator
from tools.duplicates import has_duplicate_values_in_column
from db.models import DpdHeadword
from sqlalchemy.orm.session import Session

from db.db_helpers import get_db_session
from db.models import DpdRoot, Russian, SBS, Tamil
from tools.fork_tsv import read_tsv, write_tsv
from tools.printer import printer as pr
from tools.paths import ProjectPaths
from pathlib import Path
from tools.paths_dps import DPSPaths


def expected_columns_dps(dpspth: DPSPaths) -> list[tuple[Path, str, set[str]]]:
    """List each TSV file with its ID column and the columns it must have."""
    tables = [
        (dpspth.russian_path, Russian),
        (dpspth.sbs_path, SBS),
        (dpspth.tamil_path, Tamil),
    ]
    expected = [
        (path, "id", {column.name for column in model.__mapper__.columns})
        for path, model in tables
    ]
    root_columns = {"root", "root_ru_meaning", "sanskrit_root_ru_meaning"}
    return [*expected, (dpspth.ru_root_path, "root", root_columns)]


def check_tsv_files(dpspth: DPSPaths) -> None:
    """Exit with 1 if a file is missing, has wrong columns or duplicate IDs."""
    for tsv_path, id_col, columns in expected_columns_dps(dpspth):
        pr.green_tmr(f"checking {tsv_path.name}")
        if not tsv_path.exists():
            pr.no("missing")
            pr.red(f"TSV backup file does not exist: {tsv_path}")
            sys.exit(1)

        with open(tsv_path, "r", newline="", encoding="utf-8") as f:
            header = next(csv.reader(f, delimiter="\t"), [])
        # empty column headers are dropped when the rows are loaded
        found = {name for name in header if name}
        if found != columns:
            pr.no("wrong columns")
            pr.red(f"Wrong columns in '{tsv_path}'")
            pr.red(f"  missing: {sorted(columns - found)}")
            pr.red(f"  unknown: {sorted(found - columns)}")
            sys.exit(1)

        has_dupes, dupes_list, dupes_lines = has_duplicate_values_in_column(
            tsv_path=tsv_path, column_name=id_col
        )
        if has_dupes:
            pr.no("duplicates")
            pr.red(f"Duplicate values found in '{tsv_path}' (column: '{id_col}'):")
            for val in dupes_list:
                lines = ", ".join(map(str, dupes_lines[val]))
                pr.red(f"  - Value: '{val}' found on lines: {lines}")
            pr.red("Please fix the TSV file and try again.")
            sys.exit(1)

        pr.yes("ok")


def remove_unmatched_rows_dps(tsv_paths: list[Path], headword_ids: set[str]) -> None:
    """Ask once, then remove the rows whose ID is not a headword. CI answers yes."""
    cleaned: dict[Path, list[list[str]]] = {}
    for path in tsv_paths:
        header, *rows = read_tsv(path)
        kept = [row for row in rows if row and row[0] in headword_ids]
        if len(kept) == len(rows):
            continue
        cleaned[path] = [header, *kept]
        pr.red(f"IDs in {path.name} not found in pali_word_path:")
        for row in rows:
            if not row or row[0] not in headword_ids:
                pr.red("  - " + "\t".join(row))

    if not cleaned:
        return

    if not os.environ.get("CI"):
        answer = input("Can we remove them? (y/n): ").strip().lower()
        if answer != "y":
            pr.red("Aborted by user. No TSV file was changed.")
            sys.exit(1)

    for path, rows in cleaned.items():
        write_tsv(path, rows)
        pr.green(f"Removed unused IDs from {path.name}.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="check the TSV files and stop without opening the database",
    )
    args = parser.parse_args(argv)

    pr.tic()
    pr.yellow_title("populating ru sbs tables from tsvs")

    pth = ProjectPaths()
    dpspth = DPSPaths()

    check_tsv_files(dpspth)
    if args.check_only:
        pr.toc()
        return

    # Check that all IDs in the TSV files exist in pali_word_path
    db_session = get_db_session(pth.dpd_db_path)
    pali_word_ids_query = db_session.query(DpdHeadword.id).all()
    pali_word_ids = {str(id_tuple[0]) for id_tuple in pali_word_ids_query}

    remove_unmatched_rows_dps(
        [dpspth.sbs_path, dpspth.russian_path, dpspth.tamil_path], pali_word_ids
    )

    # Re-read the cleaned data for processing
    db_session = get_db_session(pth.dpd_db_path)

    make_table_data_ru(dpspth, db_session)
    make_table_data_sbs(dpspth, db_session)
    make_table_data_ta(dpspth, db_session)
    make_root_table_data_ru(dpspth, db_session)

    pr.green_tmr("committing to db")
    db_session.commit()
    db_session.close()
    pr.yes("ok")
    pr.green_title("database restored successfully")
    pr.toc()


def get_tsv_files(original_path: Path, base_filename: str) -> list[Path]:
    """Get list of TSV files to process, handling both split and single file formats."""

    backup_dir = original_path.parent

    # Check for split files (e.g., dpd_headwords_part_*.tsv)
    split_pattern = f"{base_filename}_part_*.tsv"
    split_files = sorted(backup_dir.glob(split_pattern))

    if split_files:
        return split_files

    # Fall back to single file format
    single_file = backup_dir / f"{base_filename}.tsv"
    if single_file.exists():
        return [single_file]

    return []


def read_tsv_files(file_paths: list[Path]) -> Iterator[tuple[list[str], list[str]]]:
    """Read TSV files and yield (columns, row) tuples."""
    if not file_paths:
        return

    columns = None

    for file_path in file_paths:
        with open(file_path, "r", newline="", encoding="utf-8") as tsv_file:
            csvreader = csv.reader(tsv_file, delimiter="\t", quotechar='"')
            columns = next(csvreader)

            for row in csvreader:
                if columns:
                    yield columns, row


def make_table_data_ru(dpspth: DPSPaths, db_session: Session) -> None:
    """Read TSV and return Russian table data."""
    pr.green_tmr("creating Russian table data")
    counter = 0
    russian_files = get_tsv_files(dpspth.russian_path, "russian")
    for columns, row in read_tsv_files(russian_files):
        # Filter out empty keys that might come from empty column headers
        data = {k: v for k, v in zip(columns, row) if k}
        db_session.add(Russian(**data))
        counter += 1
    pr.yes(counter)


def make_table_data_sbs(dpspth: DPSPaths, db_session: Session) -> None:
    """Read TSV and return SBS table data."""
    pr.green_tmr("creating SBS table data")
    counter = 0
    sbs_files = get_tsv_files(dpspth.sbs_path, "sbs")
    for columns, row in read_tsv_files(sbs_files):
        # Filter out empty keys that might come from empty column headers
        data = {k: v for k, v in zip(columns, row) if k}
        db_session.add(SBS(**data))
        counter += 1
    pr.yes(counter)


def make_table_data_ta(dpspth: DPSPaths, db_session: Session) -> None:
    """Read TSV and return Tamil table data."""
    pr.green_tmr("creating Tamil table data")
    counter = 0
    tamil_files = get_tsv_files(dpspth.tamil_path, "tamil")
    for columns, row in read_tsv_files(tamil_files):
        # Filter out empty keys that might come from empty column headers
        data = {k: v for k, v in zip(columns, row) if k}
        db_session.add(Tamil(**data))
        counter += 1
    pr.yes(counter)


def make_root_table_data_ru(dpspth: DPSPaths, db_session: Session) -> None:
    """Read TSV and return ru columns from DpdRoot."""
    pr.green_tmr("filling ru in DpdRoot table")
    updated_counter = 0
    not_found_in_db_counter = 0

    # Keep track of roots found in the TSV file
    roots_in_tsv = set()

    ru_root_files = get_tsv_files(dpspth.ru_root_path, "ru_roots")
    for columns, row in read_tsv_files(ru_root_files):
        data = dict(zip(columns, row))
        roots_in_tsv.add(data["root"])

        existing_record = db_session.query(DpdRoot).filter_by(root=data["root"]).first()
        if existing_record:
            for key, value in data.items():
                setattr(existing_record, key, value)
            updated_counter += 1
        else:
            pr.red(f"Root '{data['root']}' from TSV not found in DpdRoot table.")
            not_found_in_db_counter += 1

    # Check for roots in DB not present in TSV
    all_db_roots = db_session.query(DpdRoot.root).all()
    db_roots_set = {r[0] for r in all_db_roots}

    roots_in_db_not_in_tsv = db_roots_set - roots_in_tsv
    if roots_in_db_not_in_tsv:
        pr.green(
            "Roots in DpdRoot table not found in TSV (no update performed for these):"
        )
        for root_val in sorted(
            list(roots_in_db_not_in_tsv)
        ):  # Sort for consistent output
            pr.white(f"  - {root_val}")

    pr.yes(f"Updated: {updated_counter}")
    if not_found_in_db_counter > 0:
        pr.no(f"Not found in DB: {not_found_in_db_counter}")
    if roots_in_db_not_in_tsv:
        pr.cyan(f"In DB but not TSV: {len(roots_in_db_not_in_tsv)}")


if __name__ == "__main__":
    main()
