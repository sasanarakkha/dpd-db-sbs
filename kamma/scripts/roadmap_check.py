"""Stop a commit when kamma/roadmap.md does not match the drafts and threads that are in git or staged."""

import re
import subprocess
import sys
from datetime import date
from pathlib import Path

from tools.printer import printer as pr

REPO_ROOT = Path(__file__).resolve().parents[2]
ROADMAP = "kamma/roadmap.md"
FOLDERS = ("kamma/drafts", "kamma/threads")
# Inside the .git folder: pre-commit does not stash it, and it is never published.
LOG_NAME = "roadmap_check.log"

DRAFT = re.compile(r"kamma/drafts/([\w.-]*\w)")
# Archived threads have "kamma/archive/" before the date, so they do not match.
THREAD = re.compile(r"`(?:kamma/threads/)?(\d{8}_[\w-]+)")


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True
    ).stdout


def entries(paths: str) -> set[str]:
    """The drafts and threads that the files belong to, e.g. kamma/threads/<name>."""
    parts = [path.split("/") for path in paths.splitlines()]
    return {"/".join(p[:3]) for p in parts if "/".join(p[:2]) in FOLDERS}


def named_in(roadmap: str) -> set[str]:
    drafts = {f"kamma/drafts/{name}" for name in DRAFT.findall(roadmap)}
    return drafts | {f"kamma/threads/{name}" for name in THREAD.findall(roadmap)}


def find_problems(repo: Path) -> list[str]:
    """Compare the staged state only, so unfinished work of another session does not count."""
    existing = entries(git(repo, "ls-files", *FOLDERS))
    named = named_in(git(repo, "show", f":{ROADMAP}"))
    missing = [f"not in the roadmap: {name}" for name in sorted(existing - named)]
    gone = [f"in the roadmap, but gone: {name}" for name in sorted(named - existing)]
    return missing + gone


def write_log(repo: Path, problems: list[str]) -> None:
    log = repo / git(repo, "rev-parse", "--git-path", LOG_NAME).strip()
    result = f"stopped | {'; '.join(problems)}" if problems else "ok |"
    with log.open("a", encoding="utf-8") as file:
        file.write(f"{date.today()} | {result}\n")


def run_hook(repo: Path) -> list[str]:
    """Check only commits that touch the roadmap, a draft or a thread. Log each change of their number."""
    staged = git(repo, "diff", "--cached", "--name-only", "--no-renames")
    if not entries(staged) and ROADMAP not in staged.splitlines():
        return []
    problems = find_problems(repo)
    before = entries(git(repo, "ls-tree", "-r", "--name-only", "HEAD", *FOLDERS))
    if problems or before != entries(git(repo, "ls-files", *FOLDERS)):
        write_log(repo, problems)
    return problems


def main() -> int:
    hook = "--hook" in sys.argv[1:]
    problems = run_hook(REPO_ROOT) if hook else find_problems(REPO_ROOT)
    for problem in problems:
        pr.red(problem)
    if problems:
        pr.amber(f"Update and stage {ROADMAP}: see 'Rule for this file' at its top.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
