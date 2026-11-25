#!/usr/bin/env python3

"""Move all 6 SBS example set 2 fields into set 1 when set 1 is empty but set 2 is filled."""

from sqlalchemy.orm import Session

from db.db_helpers import get_db_session
from db.models import SBS
from tools.paths import ProjectPaths
from tools.printer import printer as pr

SBS_SET_FIELDS: list[str] = [
    "source",
    "sutta",
    "example",
    "chant_pali",
    "chant_eng",
    "chapter",
]


def shift_sbs_examples(db_session: Session) -> list[int]:
    """Shift set 2 into set 1 where sbs_example_1 is empty and sbs_example_2 is not. Return moved ids."""
    moved: list[int] = []
    for sbs in db_session.query(SBS).all():
        if sbs.sbs_example_1 or not sbs.sbs_example_2:
            continue
        for field in SBS_SET_FIELDS:
            setattr(sbs, f"sbs_{field}_1", getattr(sbs, f"sbs_{field}_2"))
            setattr(sbs, f"sbs_{field}_2", "")
        moved.append(sbs.id)
        pr.green(str(sbs.id))
    db_session.commit()
    return moved


def main() -> None:
    pr.tic()
    pr.yellow_title("sbs example 2 -> 1 shift")
    pth = ProjectPaths()
    db_session = get_db_session(pth.dpd_db_path)
    moved = shift_sbs_examples(db_session)
    db_session.close()
    pr.green(f"sbs example set 2 moved to set 1 in {len(moved)} records.")
    pr.toc()


if __name__ == "__main__":
    main()
