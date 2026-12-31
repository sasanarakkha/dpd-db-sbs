"""Identifies orphaned original files missing from upstream and deletes them with `git rm` if they are unused in the active codebase."""

import argparse
import fnmatch
import json
import re
import subprocess
from pathlib import Path

from tools.printer import printer as pr

REGISTRY_PATH = Path("kamma/upstream_sync/registry.json")
MAX_SEARCHED_BYTES = 5_000_000


def run_git(args: list[str]) -> list[str]:
    result = subprocess.run(
        ["git", "-c", "core.quotepath=false"] + args, capture_output=True, text=True
    )
    if result.returncode != 0:
        return []
    return result.stdout.splitlines()


def retire_files(paths: list[str]) -> bool:
    """Delete tracked files with one `git rm`: all of them, or none if git refuses one.

    Git refuses an untracked file and a file with uncommitted work.
    """
    result = subprocess.run(
        ["git", "--literal-pathspecs", "rm", "-q", "--", *paths],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        pr.no(f"not deleted: {', '.join(paths)}")
        pr.amber(result.stderr.strip())
        return False
    return True


def is_localized(filename: str) -> bool:
    """Check if a file has localized markers in its name."""
    name = Path(filename).name.lower()
    patterns = ["ru_", "_ru.", "rus_", "_rus.", "sbs_", "_sbs.", "dps_", "_dps."]
    for p in patterns:
        if p.startswith("_") and p.endswith("."):
            base = Path(name).stem
            if base.endswith(p[:-1]):
                return True
        elif p.endswith("_"):
            if name.startswith(p):
                return True
    return False


def is_excluded(filename: str, exclusions: list[str]) -> bool:
    """Check if a file matches any pattern in no_sync_files/unique_paths."""
    for pattern in exclusions:
        if pattern.endswith("/"):
            if filename.startswith(pattern):
                return True
        elif "*" in pattern:
            if fnmatch.fnmatch(filename, pattern):
                return True
        elif filename == pattern:
            return True
    return False


def load_codebase_contents(skip_paths: set[str]) -> dict[str, str]:
    """Pre-load every text file of the active codebase, whatever its extension.

    Launchers have no extension and workflows are `.yml`, so a list of extensions
    would miss users. Ignored files, archives, binaries and big data are left out.
    """
    contents: dict[str, str] = {}
    for rel in run_git(["ls-files", "--cached", "--others", "--exclude-standard"]):
        path = Path(rel)
        if rel in skip_paths or "archive" in path.parts or not path.is_file():
            continue
        if path.stat().st_size > MAX_SEARCHED_BYTES:
            continue
        data = path.read_bytes()
        if b"\0" not in data:
            contents[rel] = data.decode("utf-8", errors="ignore")
    return contents


def find_usages(target: str, contents: dict[str, str]) -> list[str]:
    """Return the files that name `target`: its file name, or its stem.

    A short stem such as `util` counts only as a whole word.
    """
    name, stem = Path(target).name, Path(target).stem
    word = re.compile(rf"(?<!\w){re.escape(stem)}(?!\w)")
    return [
        path
        for path, content in contents.items()
        if path != target
        and (
            name in content
            or (stem in content if len(stem) > 5 else word.search(content))
        )
    ]


def shadows_of(original: str, registry: dict[str, object]) -> list[str]:
    """Return the registered local copies of `original` that exist."""
    shadows: list[str] = []
    for section in ("russian_copies", "sbs_copies", "dps_copies", "tamil_copies"):
        copies = registry.get(section, {})
        if isinstance(copies, dict):
            shadows += [
                str(shadow)
                for shadow, entry in copies.items()
                if entry.get("upstream") == original and Path(str(shadow)).exists()
            ]
    return shadows


def find_orphans(
    current_files: list[str],
    upstream_files: set[str],
    registry: dict[str, object],
) -> list[str]:
    """Return current files that are unregistered originals missing from upstream.

    A file is skipped when it matches no_sync_files, unique_paths or skip_sync_patterns
    (exact, `/` prefix or glob), is a registered shadow or inspired_by_upstream key
    (exact, or a key ending in `/` as a prefix), or carries a localized name marker.
    """
    exclusions: list[str] = []
    for section in ("no_sync_files", "unique_paths", "skip_sync_patterns"):
        value = registry.get(section, [])
        if isinstance(value, list):
            exclusions.extend(str(item) for item in value)

    shadow_keys: set[str] = set()
    for section in (
        "russian_copies",
        "sbs_copies",
        "dps_copies",
        "tamil_copies",
        "inspired_by_upstream",
    ):
        value = registry.get(section, {})
        if isinstance(value, dict):
            shadow_keys.update(str(key) for key in value)
    shadow_dirs = [k for k in shadow_keys if k.endswith("/")]

    orphans: list[str] = []
    for f in current_files:
        if is_excluded(f, exclusions):
            continue
        if f in shadow_keys:
            continue
        if any(f.startswith(d) for d in shadow_dirs):
            continue
        if is_localized(f):
            continue
        if f not in upstream_files:
            orphans.append(f)
    return orphans


def main() -> None:
    pr.tic()
    pr.green_title("test_shadow_cleanup.py")

    parser = argparse.ArgumentParser(
        description="Find and optionally delete orphaned original files."
    )
    parser.add_argument("--folder", help="The specific folder to scan for orphans")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        dest="dry_run",
        help="List the files without deleting them (default).",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        default=False,
        help="Delete the files with `git rm`. Overrides --dry-run.",
    )
    args = parser.parse_args()
    dry_run = not args.apply

    if dry_run:
        pr.amber("DRY RUN — pass --apply to delete files")

    if not REGISTRY_PATH.exists():
        pr.no(f"Registry not found at {REGISTRY_PATH}")
        return

    registry: dict[str, object] = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))

    scan_folder = args.folder
    if not scan_folder:
        pr.no("Please provide a folder using --folder. Example: --folder db/")
        return

    pr.green("scanning folder")
    pr.yes(scan_folder)

    upstream_files: set[str] = set(
        run_git(["ls-tree", "-r", "as_upstream", "--name-only"])
    )
    if not upstream_files:
        pr.no("No upstream file list: the branch as_upstream is missing")
        return
    current_files: list[str] = run_git(["ls-files", "--", scan_folder])

    orphans = find_orphans(current_files, upstream_files, registry)

    pr.green("orphaned original files")
    pr.yes(str(len(orphans))) if not orphans else pr.no(str(len(orphans)))

    if not orphans:
        pr.toc()
        return

    pr.green("pre-loading codebase for usage check")
    skip: set[str] = {str(REGISTRY_PATH), "tests/test_shadow_cleanup.py"}
    searchable = load_codebase_contents(skip)
    pr.yes("done")

    deleted = 0
    for orphan in orphans:
        targets = [orphan, *shadows_of(orphan, registry)]
        usages = {t: find_usages(t, searchable) for t in targets}

        if any(usages.values()):
            pr.amber(f"MANUAL INVESTIGATION REQUIRED: {orphan}")
            for target, users in usages.items():
                if users:
                    pr.amber(f"  {target} referenced in: {users}")
        elif dry_run:
            pr.amber(f"[DRY RUN] would delete: {', '.join(targets)}")
        elif retire_files(targets):
            pr.green("deleted")
            pr.yes(", ".join(targets))
            deleted += len(targets)

    if dry_run:
        pr.summary("dry run complete", f"{len(orphans)} orphans found, none deleted")
    else:
        pr.summary("deleted", str(deleted))

    pr.toc()


if __name__ == "__main__":
    main()
