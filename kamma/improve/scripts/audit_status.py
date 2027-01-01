"""Show which of our own scripts wait for an audit and which saved suggestions wait for the owner."""

import argparse
import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
ACCEPTED = "kamma/upstream_sync/accepted_sync.json"
REGISTRY = "kamma/upstream_sync/registry.json"
LOG = "kamma/improve/log.md"
SUGGESTIONS = "kamma/improve/suggestions"
IDEAS = "kamma/improve/ideas.md"
# What went wrong with this skill itself. From this number on, the status recommends to improve it.
LESSONS = "kamma/improve/lessons.md"
ENOUGH_LESSONS = 5
AGAIN = re.compile(r"\bagain \d{4}-\d\d-\d\d")
# The skill of the same name in the sibling repo. Each commit that changes this skill says in a line
# "Sibling: ..." what was passed on; a later commit can name a forgotten one in such a line.
OTHER_LESSONS = "../dpd-pali-courses/kamma/improve/lessons.md"
SKILL_FILES = [
    "kamma/improve",
    ".claude/commands/pipeline-improvement.md",
    *(f":!{path}" for path in (LOG, IDEAS, LESSONS, SUGGESTIONS)),
]
SIBLING_LINE = re.compile(r"^Sibling: .+", flags=re.MULTILINE)
COMMIT_NAME = re.compile(r"\b[0-9a-f]{7,40}\b")
# Old files and drafts.
NOT_REVIEWED = ("archive/", "scripts/archive/", "kamma/archive/", "kamma/threads/")
# Tests are reviewed together with their script.
TEST_FILE = re.compile(r"tests/(.*/)?(test_[^/]*|conftest)\.py")

# YYYY-MM-DD | <path> | <result> | <note> | <version>. Old lines have "#N <path>" and no version.
LOG_LINE = re.compile(r"\d{4}-\d\d-\d\d \| ([^#|][^|]*) \| .+ \| ([0-9a-f]{10})")
FIRST_CYCLE = re.compile(r"^20\d\d-\d\d-\d\d \| #\d+ (\S+) \|", flags=re.MULTILINE)
HEADER_LINE = re.compile(
    r"(Version|Kind|Summary|Behaviour|Live run|Tested|Approved|Option [A-Z]): *(\S.*)"
)
SUGGESTION_FILE = re.compile(r"(.+?)\.(md|patch|tests\.patch|[A-Z]\.patch)")
NEEDED = {
    "change": ["Version", "Summary", "Behaviour", "Live run"],
    "archive": ["Version", "Summary"],
}
LIVE_RUNS = ["none", "run", "ask", "never"]
GROUPS = ["Approved, not applied yet", "Ready", "Needs your decision", "Archive"]
IDEAS_GROUP = "Ideas for later (nothing to approve here)"
IN_WORK = "the script has changes that are not committed"


@dataclass(frozen=True)
class Script:
    path: str
    version: str
    lines: int
    in_work: bool

    @property
    def name(self) -> str:
        """The name of its suggestion files, without their endings."""
        return self.path.replace("/", "__")


@dataclass(frozen=True)
class Suggestion:
    path: str
    header: dict[str, str]
    in_work: bool

    @property
    def options(self) -> list[str]:
        return [key for key in self.header if key.startswith("Option ")]

    @property
    def group(self) -> str:
        if "Approved" in self.header:
            return GROUPS[0]
        if self.header["Kind"] == "archive":
            return GROUPS[3]
        asks = _first_word(self.header["Live run"]) == "ask"
        if self.options or asks or _first_word(self.header["Behaviour"]) != "same":
            return GROUPS[2]
        return GROUPS[1]


@dataclass(frozen=True)
class State:
    scripts: list[Script]
    audited: dict[str, list[str]]
    first_cycle: set[str]
    saved: list[Suggestion]
    untested: list[str]
    returned: list[str]
    invalid: list[str]
    leftover: list[str]
    ideas: list[str]
    lessons: list[str]

    @property
    def waiting(self) -> list[Script]:
        """The scripts that the audit has not seen in their present version.

        First those that nobody has reviewed, then those of the first cycle, then the changed ones.
        """
        held = {suggestion.path for suggestion in self.saved} | {*self.untested}
        waiting = [
            script
            for script in self.scripts
            if not script.in_work
            and script.version not in self.audited.get(script.path, [])
            and script.path not in held
        ]
        return sorted(
            waiting,
            key=lambda script: (
                script.path in self.audited,
                script.path in self.first_cycle,
            ),
        )


def git_output(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        stdout=subprocess.PIPE,
        text=True,
        errors="replace",
        check=True,
    ).stdout


def _first_word(value: str) -> str:
    return re.split(r"[ ,.:;]", value, maxsplit=1)[0].lower()


def own_scripts(root: Path) -> list[Script]:
    """The committed scripts that are neither from upstream nor copies of its scripts, by path."""
    accepted = json.loads((root / ACCEPTED).read_text(encoding="utf-8"))
    # During a sync, upstream's new scripts are here before the accepted commit moves on.
    fetched = f"refs/remotes/{accepted['last_accepted_upstream_ref']}"
    upstream = [
        accepted["last_accepted_upstream_sha"],
        *git_output(root, "for-each-ref", "--format=%(objectname)", fetched).split(),
    ]
    registry = json.loads((root / REGISTRY).read_text(encoding="utf-8"))
    copies = [
        path for key in registry if key.endswith("_copies") for path in registry[key]
    ]
    foreign = set(copies)
    for commit in upstream:
        names = git_output(root, "ls-tree", "-r", "-z", "--name-only", commit)
        foreign.update(names.split("\0"))
    folders = (*(path for path in copies if path.endswith("/")), *NOT_REVIEWED)
    changed = git_output(root, "diff", "--name-only", "-z", "HEAD").split("\0")
    scripts: list[Script] = []
    for item in git_output(root, "ls-tree", "-r", "-z", "HEAD").split("\0"):
        info, _, path = item.partition("\t")
        suffix = Path(path).suffix
        if suffix not in ("", ".py", ".sh"):
            continue
        if path in foreign or path.startswith(folders) or TEST_FILE.fullmatch(path):
            continue
        file = root / path
        in_work = path in changed
        text = ""
        if file.is_file():
            text = file.read_text(encoding="utf-8", errors="replace")
        elif in_work and " blob " in info:
            # Deleted, not committed: only the committed text shows whether it is a script.
            text = git_output(root, "show", f"HEAD:{path}")
        if not suffix and not text.startswith("#!"):
            continue
        if text.strip() or in_work:
            version = info.split()[2][:10]
            scripts.append(Script(path, version, len(text.splitlines()), in_work))
    return sorted(scripts, key=lambda script: script.path)


def audited_versions(root: Path) -> dict[str, list[str]]:
    """All versions that the log names for each script, oldest line first."""
    versions: dict[str, list[str]] = {}
    for line in (root / LOG).read_text(encoding="utf-8").splitlines():
        if match := LOG_LINE.fullmatch(line.strip()):
            versions.setdefault(match[1], []).append(match[2])
    return versions


def first_cycle_paths(root: Path) -> set[str]:
    """The scripts that were reviewed in June and July 2026, before the log had versions."""
    return set(FIRST_CYCLE.findall((root / LOG).read_text(encoding="utf-8")))


def read_items(file: Path) -> list[str]:
    """The list items of the ideas or the lessons; each file appears with its first item."""
    lines = file.read_text(encoding="utf-8").splitlines() if file.is_file() else []
    return [line.removeprefix("- ") for line in lines if line.startswith("- ")]


def read_header(file: Path) -> dict[str, str]:
    """The fields above the first section of a suggestion file."""
    head = file.read_text(encoding="utf-8").split("\n## ", maxsplit=1)[0]
    matches = (HEADER_LINE.fullmatch(line.strip()) for line in head.splitlines())
    return {match[1]: match[2] for match in matches if match}


def find_fault(header: dict[str, str], stem: Path) -> str | None:
    """What makes a suggestion unusable; `stem` is its path without the ending."""
    kind = header.get("Kind", "")
    if kind not in NEEDED:
        return 'the line "Kind:" must be change or archive'
    for key in NEEDED[kind]:
        if key not in header:
            return f'no line "{key}:"'
    if kind == "archive":
        return None
    if _first_word(header["Live run"]) not in LIVE_RUNS:
        return f'the line "Live run:" must begin with {", ".join(LIVE_RUNS)}'
    letters = [
        key.removeprefix("Option ") for key in header if key.startswith("Option ")
    ]
    for ending in ["patch", *(f"{letter}.patch" for letter in letters)]:
        if not Path(f"{stem}.{ending}").is_file():
            return f"no file {stem.name}.{ending}"
    return None


def read_state(root: Path) -> State:
    scripts = own_scripts(root)
    audited = audited_versions(root)
    folder = root / SUGGESTIONS
    by_name = {script.name: script for script in scripts}
    saved: list[Suggestion] = []
    untested: list[str] = []
    returned: list[str] = []
    invalid: list[str] = []
    leftover: list[str] = []
    for file in sorted(folder.glob("[!.]*")):
        match = SUGGESTION_FILE.fullmatch(file.name)
        script = by_name.get(match[1]) if match else None
        if script is None or script.version in audited.get(script.path, []):
            leftover.append(f"{SUGGESTIONS}/{file.name}")
            continue
        if file.suffix != ".md":
            continue
        header = read_header(file)
        version = header.get("Version", script.version)
        if version != script.version:
            reason = "came back" if version == "failed" else "the script has changed"
            returned.append(f"{script.path} ({reason})")
        elif _first_word(header.get("Tested", "yes")) == "no":
            untested.append(script.path)
        elif fault := find_fault(header, folder / script.name):
            invalid.append(f"{SUGGESTIONS}/{file.name}: {fault}")
        else:
            saved.append(Suggestion(script.path, header, script.in_work))
    saved.sort(key=lambda suggestion: (GROUPS.index(suggestion.group), suggestion.path))
    return State(
        scripts,
        audited,
        first_cycle_paths(root),
        saved,
        untested,
        returned,
        invalid,
        leftover,
        read_items(root / IDEAS),
        read_items(root / LESSONS),
    )


def last_audited(root: Path, path: str, versions: list[str]) -> str | None:
    """The newest audited version that the script really had: a saved change may never have been applied."""
    history = git_output(root, "log", "--format=", "--raw", "--no-abbrev", "--", path)
    return next((version for version in reversed(versions) if version in history), None)


def lesson_line(lessons: list[str]) -> str:
    """How often the skill went wrong, and whether it is time to improve it. It is only a hint."""
    # "again <date>": the same lesson once more.
    count = len(lessons) + sum(len(AGAIN.findall(lesson)) for lesson in lessons)
    serious = sum(
        lesson.lstrip("*").lower().startswith("serious") for lesson in lessons
    )
    line = f"Lessons about this skill: {count}"
    if serious:
        line += f", {serious} serious"
    if serious or count >= ENOUGH_LESSONS:
        line += (
            " (recommended: /pipeline-improvement improve; nothing has to wait for it)"
        )
    return line


def sibling_lines(root: Path) -> list[str]:
    """Changes of this skill that the other one was not told about, and what still waits there."""
    other = root / OTHER_LESSONS
    sent = [
        item for item in read_items(other) if re.search(rf", from {root.name} ", item)
    ]
    recorded = git_output(root, "log", "--grep=^Sibling: ", "--format=%B")
    told = COMMIT_NAME.findall(
        "\n".join([*SIBLING_LINE.findall(recorded), *sent]),
    )
    log = git_output(
        root, "log", "--no-merges", "--format=%H%n%h %s%n%B%x00", "--", *SKILL_FILES
    )
    commits = [entry.strip().split("\n", 2) for entry in log.split("\0")[:-1]]
    has_line = [bool(SIBLING_LINE.search(body)) for _, _, body in commits]
    # Newest first. What is older than the first commit with such a line is from before this rule.
    start = len(has_line) - has_line[::-1].index(True) if True in has_line else 0
    forgotten = [
        title
        for (commit, title, _), line in zip(commits[:start], has_line, strict=False)
        if not line and not commit.startswith(tuple(told))
    ]
    lines = [f"Not passed on to the other skill: {title}" for title in forgotten[::-1]]
    if sent:
        lines.append(f"Waiting in the other skill: {len(sent)}")
    return lines


def status_lines(state: State) -> list[str]:
    approved = sum(suggestion.group == GROUPS[0] for suggestion in state.saved)
    note = f" ({approved} approved, not applied yet)" if approved else ""
    waiting = state.waiting
    size = sum(script.lines for script in waiting)
    counts = f"Scripts waiting for the audit: {len(waiting)} ({size} lines)"
    if waiting:
        unseen = [script.path for script in waiting if script.path not in state.audited]
        old = sum(path in state.first_cycle for path in unseen)
        counts += f", {len(unseen) - old} never reviewed, {old} from the first cycle"
    lines = [f"Saved suggestions: {len(state.saved)}{note}", counts]
    if state.ideas:
        lines.append(f"Ideas for later: {len(state.ideas)}")
    if state.lessons:
        lines.append(lesson_line(state.lessons))
    lines += [
        f"In work, left out: {script.path}"
        for script in state.scripts
        if script.in_work
    ]
    lines += [f"Not tested yet: {path}" for path in state.untested]
    lines += [f"Back to the audit: {item}" for item in state.returned]
    lines += [f"Invalid: {item}" for item in state.invalid]
    lines += [f"Leftover: {item}" for item in state.leftover]
    return lines


def next_lines(root: Path, state: State) -> list[str]:
    untested = [f"Not tested yet: {len(state.untested)}"] if state.untested else []
    if not state.waiting:
        return ["Nothing waits.", *untested]
    script = state.waiting[0]
    audited = last_audited(root, script.path, state.audited.get(script.path, []))
    lines = [
        f"Script: {script.path}",
        f"Version: {script.version}",
        f"Audited before: {audited or 'never'}",
        f"Lines: {script.lines}",
        f"Name: {script.name}",
    ]
    older = f"{SUGGESTIONS}/{script.name}.md"
    if (root / older).is_file():
        lines.append(f"Older suggestion: {older}")
    return [*lines, f"Waiting after this one: {len(state.waiting) - 1}", *untested]


def suggestion_lines(state: State) -> list[str]:
    lines: list[str] = [] if state.saved else ["No suggestion waits."]
    for number, suggestion in enumerate(state.saved, start=1):
        header = suggestion.header
        if suggestion.group not in lines:
            lines.append(suggestion.group)
        lines.append(f"  {number}. {suggestion.path}: {header['Summary']}")
        shown = ["Approved", *suggestion.options]
        if _first_word(header.get("Behaviour", "same")) != "same":
            shown.append("Behaviour")
        if _first_word(header.get("Live run", "none")) != "none":
            shown.append("Live run")
        lines += [f"     {key}: {header[key]}" for key in shown if key in header]
        if suggestion.in_work:
            lines.append(f"     In work: {IN_WORK}")
    if state.ideas:
        lines.append(IDEAS_GROUP)
    for number, idea in enumerate(state.ideas, start=len(state.saved) + 1):
        lines.append(f"  {number}. {idea}")
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument(
        "--next", action="store_true", help="the next script for the audit"
    )
    choice.add_argument(
        "--suggestions", action="store_true", help="the saved suggestions"
    )
    args = parser.parse_args()
    state = read_state(REPO_ROOT)
    if args.next:
        lines = next_lines(REPO_ROOT, state)
    elif args.suggestions:
        lines = suggestion_lines(state)
    else:
        lines = [*status_lines(state), *sibling_lines(REPO_ROOT)]
    print("\n".join(lines))


if __name__ == "__main__":
    main()
