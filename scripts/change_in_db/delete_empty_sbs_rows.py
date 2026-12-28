#!/usr/bin/env python3

"""Delete the SBS rows that have no content in any column, left by old DPS tab saves."""

import argparse
from pathlib import Path

from sqlalchemy import and_, or_

from db.db_helpers import get_db_session
from db.models import SBS
from tools.paths import ProjectPaths
from tools.printer import printer as pr


def main(dry_run: bool = False) -> None:
    pr.tic()
    pr.yellow_title("deleting empty SBS rows")
    if dry_run:
        pr.amber("dry run: nothing is deleted")

    db_path: Path = ProjectPaths().dpd_db_path
    db_session = get_db_session(db_path)

    pr.green_tmr("finding rows without content")
    is_empty = and_(
        *(
            or_(column.is_(None), column == "")
            for column in SBS.__table__.columns
            if column.name != "id"
        )
    )
    total = db_session.query(SBS).count()
    empty = db_session.query(SBS).filter(is_empty).count()
    pr.yes(f"{empty} of {total}")

    if empty and not dry_run:
        pr.green_tmr("deleting")
        deleted = (
            db_session.query(SBS).filter(is_empty).delete(synchronize_session=False)
        )
        db_session.commit()
        pr.yes(deleted)

    db_session.close()
    pr.toc()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Delete SBS rows without content.")
    parser.add_argument(
        "--dry-run", action="store_true", help="Count the rows, delete nothing"
    )
    args = parser.parse_args()
    main(dry_run=args.dry_run)
