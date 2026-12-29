"""List finished verb forms whose root family differs from every present verb named in derived_from (read-only)."""

import re
from collections import defaultdict

from sqlalchemy.orm import load_only

from db.db_helpers import get_db_session
from db.models import DpdHeadword
from tools.paths import ProjectPaths
from tools.printer import printer as pr

VERB_FORMS = {"aor", "fut", "opt", "abs", "ger", "inf", "pp", "prp", "ptp"}


def clean(lemma: str) -> str:
    """Remove the number from a headword."""
    return re.sub(r" \d.*$", "", lemma)


def find_mismatches(
    headwords: list[DpdHeadword],
) -> list[tuple[DpdHeadword, list[DpdHeadword]]]:
    """Return each verb form with the present verbs that do not share its family."""
    present: dict[str, list[DpdHeadword]] = defaultdict(list)
    for i in headwords:
        if i.pos == "pr":
            present[clean(i.lemma_1)].append(i)

    found: list[tuple[DpdHeadword, list[DpdHeadword]]] = []
    for i in headwords:
        if i.pos not in VERB_FORMS or i.compound_type:
            continue
        if not (i.meaning_1 and i.derived_from and i.family_root):
            continue
        parents = present.get(clean(i.derived_from), [])
        if (
            parents
            and all(p.meaning_1 for p in parents)
            and all(p.family_root != i.family_root for p in parents)
        ):
            found.append((i, parents))
    return found


def main() -> None:
    """Print the candidates."""
    pr.green_tmr("comparing verb forms with their verbs")
    db_session = get_db_session(ProjectPaths().dpd_db_path)
    columns = (
        DpdHeadword.id,
        DpdHeadword.lemma_1,
        DpdHeadword.pos,
        DpdHeadword.meaning_1,
        DpdHeadword.derived_from,
        DpdHeadword.family_root,
        DpdHeadword.compound_type,
    )
    found = find_mismatches(
        db_session.query(DpdHeadword).options(load_only(*columns)).all()
    )
    pr.no(f"{len(found)} candidates")
    for i, parents in found:
        verbs = ", ".join(f"{p.lemma_1} ({p.family_root})" for p in parents)
        pr.amber(f"{i.id} {i.lemma_1} ({i.family_root}) < {verbs}")
    db_session.close()


if __name__ == "__main__":
    main()
