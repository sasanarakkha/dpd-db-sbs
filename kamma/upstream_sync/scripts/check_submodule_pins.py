#!/usr/bin/env python3

"""Report submodule pins that a fresh checkout could not fetch, without changing any pointer."""

import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal

from kamma.upstream_sync.scripts.registry_helper import (
    REPO_ROOT,
    get_prep_manifest_path,
    load_accepted_sync_state,
    load_prep_manifest,
)
from tools.printer import printer as pr

GITLINK_MODE = "160000"
GH_TIMEOUT_SECONDS = 60
GITHUB_URL = re.compile(r"^https://github\.com/([^/]+/[^/]+?)(?:\.git)?/?$")

PinStatus = Literal["exists", "missing", "unknown"]


def _git(args: list[str], repo_root: Path) -> str:
    """Run a read-only git command and return its output."""
    return subprocess.run(
        ["git", *args], cwd=repo_root, capture_output=True, text=True, check=True
    ).stdout


def read_our_pins(repo_root: Path) -> dict[str, str]:
    """Return submodule path -> pinned SHA from the index, so it works before the commit."""
    pins: dict[str, str] = {}
    for record in _git(["ls-files", "-s", "-z"], repo_root).split("\0"):
        if record.startswith(f"{GITLINK_MODE} "):
            meta, path = record.split("\t", 1)
            pins[path] = meta.split(" ")[1]
    return pins


def read_upstream_paths(upstream_sha: str, repo_root: Path) -> set[str]:
    """Return the submodule paths that upstream has at the given commit."""
    records = _git(["ls-tree", "-r", "-z", upstream_sha], repo_root).split("\0")
    return {
        record.split("\t", 1)[1]
        for record in records
        if record.startswith(f"{GITLINK_MODE} ")
    }


def read_submodule_urls(repo_root: Path) -> dict[str, str]:
    """Return submodule path -> URL from .gitmodules."""
    output = _git(
        ["config", "-z", "-f", ".gitmodules", "--get-regexp", r"\.(path|url)$"],
        repo_root,
    )
    paths: dict[str, str] = {}
    urls: dict[str, str] = {}
    for record in output.split("\0"):
        if not record:
            continue
        key, value = record.split("\n", 1)
        name, field = key.rsplit(".", 1)
        (paths if field == "path" else urls)[name] = value
    return {path: urls[name] for name, path in paths.items() if name in urls}


def run_gh_lookup(repo: str, sha: str) -> subprocess.CompletedProcess[str]:
    """Ask GitHub for one commit."""
    return subprocess.run(
        ["gh", "api", f"repos/{repo}/commits/{sha}", "--silent"],
        capture_output=True,
        text=True,
        check=False,
        timeout=GH_TIMEOUT_SECONDS,
    )


def lookup_pin(url: str | None, sha: str) -> tuple[PinStatus, str]:
    """Return whether the commit exists on GitHub, and the reason if that is unknown."""
    match = GITHUB_URL.match(url or "")
    if match is None:
        return "unknown", f"not a GitHub URL: {url}"
    try:
        result = run_gh_lookup(match.group(1), sha)
    except (OSError, subprocess.TimeoutExpired) as e:
        return "unknown", str(e)
    if result.returncode == 0:
        return "exists", ""
    if "(HTTP 422)" in result.stderr:
        return "missing", ""
    return "unknown", result.stderr.strip()


def check_submodule_pins(upstream_sha: str, repo_root: Path = REPO_ROOT) -> int:
    """Check every pin and return 1 if any is missing, absent or could not be checked."""
    pr.green_tmr("checking submodule pins")
    try:
        pins = read_our_pins(repo_root)
        upstream_paths = read_upstream_paths(upstream_sha, repo_root)
        urls = read_submodule_urls(repo_root)
    except subprocess.CalledProcessError as e:
        pr.no("git failed")
        pr.red(e.stderr.strip())
        return 1

    with ThreadPoolExecutor() as executor:
        results = executor.map(
            lambda item: lookup_pin(urls.get(item[0]), item[1]), pins.items()
        )
        lookups = list(zip(pins.items(), results, strict=True))

    problems = [
        f"no pointer in our index: {path}"
        for path in sorted((upstream_paths | set(urls)) - set(pins))
    ]
    for (path, sha), (status, reason) in lookups:
        if status == "missing":
            problems.append(f"missing on GitHub: {path} {sha}")
        elif status == "unknown":
            problems.append(f"could not check: {path} {sha} ({reason})")

    if problems:
        pr.no(f"{len(problems)} problems")
        for problem in problems:
            pr.amber(problem)
        return 1
    pr.yes(f"{len(pins)} ok")
    return 0


def main() -> int:
    """Parse CLI arguments and check the pins against the right upstream commit."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "thread_dir",
        nargs="?",
        help="Sync thread; without it the last accepted upstream commit is used.",
    )
    args = parser.parse_args()

    if args.thread_dir:
        manifest = load_prep_manifest(get_prep_manifest_path(args.thread_dir))
        upstream_sha = manifest.to_upstream_sha
    else:
        upstream_sha = load_accepted_sync_state().last_accepted_upstream_sha
    return check_submodule_pins(upstream_sha)


if __name__ == "__main__":
    sys.exit(main())
