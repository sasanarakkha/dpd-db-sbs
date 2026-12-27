"""Safe read, write and ID remap for the fork's TSV files, which are the only copies."""

import csv
import shutil
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from tempfile import NamedTemporaryFile


def read_tsv(path: Path) -> list[list[str]]:
    """Return all rows of a TSV file, the header first."""
    with path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.reader(f, delimiter="\t"))


def write_tsv(path: Path, rows: Iterable[Sequence[object]]) -> None:
    """Write rows with every cell quoted; an interrupted write keeps the old file."""
    temp_path: Path | None = None
    try:
        with NamedTemporaryFile(
            "w",
            newline="",
            encoding="utf-8",
            dir=path.parent,
            prefix=f"{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as f:
            temp_path = Path(f.name)
            csv.writer(f, delimiter="\t", quoting=csv.QUOTE_ALL).writerows(rows)
        if path.exists():
            shutil.copymode(path, temp_path)
        else:
            temp_path.chmod(0o644)
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def remap_ids(path: Path, id_map: Mapping[str, object]) -> int:
    """Replace first-column IDs found in id_map; return the number of rows changed."""
    rows = read_tsv(path)
    replaced = 0
    for row in rows:
        if row and row[0] in id_map:
            row[0] = str(id_map[row[0]])
            replaced += 1
    if replaced:
        write_tsv(path, rows)
    return replaced
