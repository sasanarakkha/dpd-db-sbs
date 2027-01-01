# Generate Markdown vocabulary and abbreviation pages for dpd-pali-courses, then commit them there.

import argparse
import csv
import subprocess
import sys
from pathlib import Path

from sqlalchemy import or_
from sqlalchemy.orm import joinedload

from db.db_helpers import get_db_session
from db.models import SBS, DpdHeadword
from tools.paths import ProjectPaths
from tools.printer import printer as pr


def generate_vocab(db_session, output_dir: Path) -> None:
    """Iterate SBS classes 2-29, skip empty, write cumulative Markdown vocabulary files for web."""
    pr.green("vocab")

    vocab_dir = output_dir / "vocab"
    vocab_dir.mkdir(parents=True, exist_ok=True)

    total_files = 0
    unnumbered_ids: set[int] = set()
    # Pages start at class 2, the words of class 1 are on every page
    for sbs_class in range(2, 30):
        words = (
            db_session.query(DpdHeadword)
            .options(joinedload(DpdHeadword.sbs))
            .join(SBS)
            .filter(
                # an empty class number is empty text, not NULL
                or_(SBS.sbs_class == "", SBS.sbs_class <= sbs_class),
                SBS.class_anki >= 1,
                SBS.class_anki <= sbs_class,
            )
            .all()
        )

        if not words:
            continue

        # By class number, words without one last, then by lemma_1
        words.sort(key=lambda x: (not x.sbs.sbs_class, x.sbs.sbs_class or 0, x.lemma_1))
        unnumbered_ids.update(word.id for word in words if not word.sbs.sbs_class)

        filename = vocab_dir / f"class-{sbs_class:02d}.md"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(f"# Class {sbs_class} Vocabulary\n\n")
            f.write("| Pāḷi | POS | Meaning | Root | Construction | Pattern | cl. |\n")
            f.write("| --- | --- | --- | --- | --- | --- | --- |\n")

            for word in words:
                if word.rt:
                    root_value = f"{word.root_clean} {word.rt.root_group} {word.root_sign} ({word.rt.root_meaning})"
                else:
                    root_value = word.root_key if word.root_key else ""

                # Replace markdown pipes to avoid broken tables
                pali = word.lemma_1.replace("|", "\\|")
                pos = word.pos.replace("|", "\\|")
                meaning = word.meaning_1.replace("|", "\\|")
                root = root_value.replace("|", "\\|")
                construction = (
                    word.construction_line1.replace("|", "\\|")
                    if word.construction_line1
                    else ""
                )
                pattern = word.pattern.replace("|", "\\|") if word.pattern else ""

                # Use word.sbs.sbs_class for the class column
                f.write(
                    f"| {pali} | {pos} | {meaning} | {root} | {construction} | {pattern} | {word.sbs.sbs_class or ''} |\n"
                )

        total_files += 1

    if total_files > 0:
        pr.yes(f"{total_files} files")
    else:
        pr.no("0 files")

    if unnumbered_ids:
        pr.amber(f"{len(unnumbered_ids)} words without a class number")


def generate_vocab_index(output_dir: Path) -> None:
    """Generate index file for vocabulary section."""
    pr.green("vocab index")

    vocab_dir = output_dir / "vocab"
    vocab_dir.mkdir(parents=True, exist_ok=True)

    index_file = vocab_dir / "index.md"

    files = sorted([f for f in vocab_dir.glob("class-*.md")])
    if not files:
        pr.no("no class files found")
        return

    with open(index_file, "w", encoding="utf-8") as f:
        f.write("# Vocabulary Reference\n\n")
        f.write(
            "Each class includes the vocabulary from all previous classes (see homework).\n\n"
        )

        for file in files:
            class_num = int(file.stem.split("-")[1])
            f.write(f"- [Class {class_num}]({file.name})\n")

    pr.yes("ok")


def generate_abbreviations(pth: ProjectPaths, output_dir: Path) -> bool:
    """Read abbreviations.tsv, filter, and write to single Markdown file.

    Returns False if the file could not be made.
    """
    pr.green("abbrev")

    tsv_path = pth.abbreviations_tsv_path
    if not tsv_path.exists():
        pr.no(f"File not found: {tsv_path}")
        return False

    output_file = output_dir / "abbreviations.md"

    try:
        with open(tsv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter="\t")

            rows = []
            for row in reader:
                abbrev = row.get("abbrev", "")
                # Filter: drop rows where abbrev contains uppercase letters
                if any(c.isupper() for c in abbrev):
                    continue
                rows.append(row)

        if not rows:
            pr.no("no matching abbreviations")
            return False

        with open(output_file, "w", encoding="utf-8") as f:
            f.write("# Abbreviations\n\n")
            f.write("| abbrev | meaning | pāli | example | explanation |\n")
            f.write("| --- | --- | --- | --- | --- |\n")

            for row in rows:
                abbrev = row.get("abbrev", "").replace("|", "\\|")
                meaning = row.get("meaning", "").replace("|", "\\|")
                pali = row.get("pāli", "").replace("|", "\\|")
                example = row.get("example", "").replace("|", "\\|")
                explanation = row.get("explanation", "").replace("|", "\\|")
                f.write(
                    f"| {abbrev} | {meaning} | {pali} | {example} | {explanation} |\n"
                )

        pr.yes("ok")
    except (OSError, csv.Error) as e:
        pr.no(f"Error processing abbreviations: {e}")
        return False
    return True


DPD_DB_ROOT = Path(__file__).resolve().parents[2]
COMMIT_MESSAGE = "docs: refresh DPD vocab exports"


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=False
    )


def commit_generated(output_dir: Path, dpd_db_root: Path = DPD_DB_ROOT) -> str:
    """Commit the regenerated pages in the git repo that holds output_dir.

    Only output_dir is committed (pathspec commit), so other staged work in that repo
    stays out. Skipped when output_dir is not in a git repo or sits inside dpd-db itself
    (e.g. the CI run into temp/). Returns the outcome: committed, no changes, skipped, failed.
    """
    pr.green_tmr("commit generated pages")
    top = _git(output_dir, "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        pr.yes("skipped")
        pr.amber(f"not a git repo: {output_dir}")
        return "skipped"
    repo = Path(top.stdout.strip()).resolve()
    if repo == dpd_db_root.resolve():
        pr.yes("skipped")
        pr.amber(f"output is inside dpd-db: {output_dir}")
        return "skipped"
    rel = output_dir.resolve().relative_to(repo).as_posix()
    if not _git(repo, "status", "--porcelain", "--", rel).stdout.strip():
        pr.yes("no changes")
        return "no changes"
    for args in (("add", "--", rel), ("commit", "-m", COMMIT_MESSAGE, "--", rel)):
        result = _git(repo, *args)
        if result.returncode != 0:
            pr.no("failed")
            pr.amber(f"git {args[0]}: {(result.stderr or result.stdout).strip()}")
            pr.red(
                f"{rel} in {repo} is NOT committed. Please make sure it is committed on "
                f"its own before anything else: git -C {repo} add -- {rel} && "
                f'git -C {repo} commit -m "{COMMIT_MESSAGE}" -- {rel}'
            )
            return "failed"
    pr.yes("committed")
    return "committed"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path.home() / "Documents" / "dpd-pali-courses" / "docs" / "generated",
    )
    args = parser.parse_args()
    output_dir: Path = args.output_dir

    pth = ProjectPaths()
    db_session = get_db_session(pth.dpd_db_path)

    output_dir.mkdir(parents=True, exist_ok=True)

    generate_vocab(db_session, output_dir)
    generate_vocab_index(output_dir)
    abbreviations_ok = generate_abbreviations(pth, output_dir)

    db_session.close()

    commit_result = commit_generated(output_dir)

    if not abbreviations_ok or commit_result == "failed":
        sys.exit(1)


if __name__ == "__main__":
    main()
