"""Find values that stand more than once in a column of a TSV file."""

import csv
from collections import defaultdict
from pathlib import Path


def has_duplicate_values_in_column(
    tsv_path: Path,
    column_name: str | None = None,
    column_index: int | None = 0,
) -> tuple[bool, list[str], dict[str, list[int]]]:
    """
    Checks a TSV file for duplicate values in a specified column.

    Args:
        tsv_path: Path to the TSV file.
        column_name: Name of the column to check. Takes precedence over column_index.
        column_index: Index of the column to check (default is 0 for the first column).
                      Used if column_name is None.

    Returns:
        A tuple: (has_duplicates, list_of_duplicate_values, dict_of_duplicates_with_line_numbers)
        - bool: True if duplicates are found, False otherwise.
        - list[str]: A list of the values that were found to be duplicates.
        - dict[str, list[int]]: A dictionary where keys are duplicate values and
                                values are lists of the lines in the file (1-based,
                                including header) where the rows with them begin.
                                A row takes several lines if a cell has line breaks.

    Raises:
        FileNotFoundError: If tsv_path does not exist.
        ValueError: If column_name is provided but not found in headers,
                    or if column_index is out of bounds.
    """
    if not tsv_path.exists():
        raise FileNotFoundError(f"TSV file not found at: {tsv_path}")

    line_numbers_for_values: dict[str, list[int]] = defaultdict(list)
    target_col_idx: int = -1

    with tsv_path.open("r", newline="", encoding="utf-8") as tsvfile:
        reader = csv.reader(tsvfile, delimiter="\t")

        try:
            header = next(reader)
        except StopIteration:  # Empty file
            return False, [], {}

        if column_name:
            try:
                target_col_idx = header.index(column_name)
            except ValueError:
                raise ValueError(
                    f"Column name '{column_name}' not found in TSV header: {header}"
                )
        elif column_index is not None:
            if not (0 <= column_index < len(header)):
                raise ValueError(
                    f"Column index {column_index} is out of bounds for TSV with {len(header)} columns."
                )
            target_col_idx = column_index
        else:  # Should not happen if defaults are set, but as a safeguard
            raise ValueError("Either column_name or column_index must be specified.")

        first_line = reader.line_num + 1
        for row in reader:
            if target_col_idx < len(row):  # short rows have no value to compare
                line_numbers_for_values[row[target_col_idx]].append(first_line)
            first_line = reader.line_num + 1

    duplicate_lines = {
        value: lines
        for value, lines in line_numbers_for_values.items()
        if len(lines) > 1
    }
    return bool(duplicate_lines), list(duplicate_lines), duplicate_lines
