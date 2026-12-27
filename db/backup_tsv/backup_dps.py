#!/usr/bin/env python3

"""Save latest Russian, Tamil, SBS, and roots tables to backup_tsv folder."""

import subprocess
from collections.abc import Sequence
from pathlib import Path

from sqlalchemy.orm.session import Session

from db.db_helpers import get_db_session
from db.models import SBS, DpdRoot, Russian, Tamil
from tools.fork_tsv import write_tsv
from tools.paths import ProjectPaths
from tools.paths_dps import DPSPaths
from tools.printer import printer as pr


def backup_dps():
    pr.tic()
    pr.yellow_title("backing russian, sbs, and tamil tables to tsv")
    pth = ProjectPaths()
    dpspth = DPSPaths()
    db_session = get_db_session(pth.dpd_db_path)
    backup_ru(db_session, dpspth)
    backup_sbs(db_session, dpspth)
    backup_ta(db_session, dpspth)
    backup_roots_ru(db_session, dpspth)
    db_session.close()
    pr.toc()


def _write_table(
    path: Path,
    model: type[Russian] | type[SBS] | type[Tamil],
    records: Sequence[object],
) -> None:
    """Write all columns of a table's records to TSV."""
    column_names = [column.name for column in model.__mapper__.columns]
    rows = [[getattr(i, name) for name in column_names] for i in records]
    write_tsv(path, [column_names, *rows])


def backup_ru(db_session: Session, dpspth: DPSPaths, custom_path: str = ""):
    """Backup Russian table to TSV."""
    pr.green_tmr("checking Russian table")

    # Query the Russian table
    db = db_session.query(Russian).all()

    # Check if the table is empty
    if not db:
        pr.red("Error: The Russian table is empty. Backup aborted.")
        return

    # Proceed with backup if the table is not empty
    pr.green_tmr("writing Russian table")

    # Use the custom path if provided, otherwise use the default path
    russian_path = custom_path if custom_path else dpspth.russian_path

    _write_table(Path(russian_path), Russian, db)


def backup_sbs(db_session: Session, dpspth: DPSPaths, custom_path: str = ""):
    """Backup SBS tables to TSV."""
    pr.green_tmr("checking SBS table")

    # Query the SBS table
    db = db_session.query(SBS).all()

    # Check if the table is empty
    if not db:
        pr.red("Error: The SBS table is empty. Backup aborted.")
        return

    # Proceed with backup if the table is not empty
    pr.green_tmr("writing SBS table")

    # Use the custom path if provided, otherwise use the default path
    sbs_path = custom_path if custom_path else dpspth.sbs_path

    _write_table(Path(sbs_path), SBS, db)


def backup_ta(db_session: Session, dpspth: DPSPaths, custom_path: str = ""):
    """Backup Tamil table to TSV."""
    pr.green_tmr("checking Tamil table")

    # Query the Tamil table
    db = db_session.query(Tamil).all()

    # Check if the table is empty
    if not db:
        pr.red("Error: The Tamil table is empty. Backup aborted.")
        return

    # Proceed with backup if the table is not empty
    pr.green_tmr("writing Tamil table")

    # Use the custom path if provided, otherwise use the default path
    tamil_path = custom_path if custom_path else dpspth.tamil_path

    _write_table(Path(tamil_path), Tamil, db)


def backup_roots_ru(db_session: Session, dpspth: DPSPaths, custom_path: str = ""):
    """Backup Ru columns from the DpdRoot to TSV."""
    pr.green_tmr("checking DpdRoot table")

    # Query DpdRoot table
    db = db_session.query(DpdRoot).all()

    # Check if the table is empty
    if not db:
        pr.red("Error: DpdRoot table is empty. Backup aborted.")
        return

    # All blank happens after a rebuild that stopped halfway; keep the old file.
    if not any(record.root_ru_meaning for record in db):
        pr.red("Error: No root has a Russian meaning. Backup aborted.")
        return

    # Proceed with backup if the table is not empty
    pr.green_tmr("writing Ru columns from the DpdRoot table")

    # Check for rows where root.sanskrit_root is not "-" and root_sanskrit_root_ru_meaning is empty
    for record in db:
        if record.sanskrit_root != "-" and not record.sanskrit_root_ru_meaning:
            pr.red(f"No root_sanskrit_root_ru_meaning: {record}")
        if not record.root_ru_meaning:
            pr.red(f"No root_ru_meaning: {record}")

    # Use the custom path if provided, otherwise use the default path
    ru_root_path = custom_path if custom_path else dpspth.ru_root_path

    used_columns = ["root", "root_ru_meaning", "sanskrit_root_ru_meaning"]
    column_names = [
        column.name
        for column in DpdRoot.__mapper__.columns
        if column.name in used_columns
    ]
    rows = [[getattr(i, name) for name in column_names] for i in db]
    write_tsv(Path(ru_root_path), [column_names, *rows])


def git_commit_dps() -> None:
    pr.green_tmr("committing changes to GitHub")
    files_to_add = [
        "db/backup_tsv/russian.tsv",
        "db/backup_tsv/sbs.tsv",
        "db/backup_tsv/ru_roots.tsv",
    ]
    try:
        # Path-limited commit (upstream backup_dpd_headwords_and_roots.py): commits exactly
        # these files and ignores whatever else other sessions have staged.
        subprocess.run(
            ["git", "commit", "-m", "backup russian & sbs", "--", *files_to_add],
            check=True,
            capture_output=True,
            text=True,
        )
        pr.yes("ok")
    except subprocess.CalledProcessError as e:
        pr.no(e.stderr.strip())
    except FileNotFoundError as e:
        pr.no(f"{e}")


if __name__ == "__main__":
    backup_dps()
