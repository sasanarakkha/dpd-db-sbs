"""Tests for audit_status.py with real, small git repositories."""

import json
import subprocess
from pathlib import Path

import pytest

from kamma.improve.scripts import audit_status
from kamma.improve.scripts.audit_status import read_state

COPIES = {
    "russian_copies": {"tools/copy_ru.py": {}},
    "sbs_copies": {"exporter/sbs_pages/": {}},
}


class Repo:
    """A git repository with tools/upstream.py from upstream and tools/a.py of our own."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.git("init", "-q")
        self.write("tools/upstream.py", "x = 1\n")
        self.commit()
        accepted = {
            "last_accepted_upstream_sha": self.git("rev-parse", "HEAD"),
            "last_accepted_upstream_ref": "upstream/main",
        }
        self.write("kamma/upstream_sync/accepted_sync.json", json.dumps(accepted))
        self.write("kamma/upstream_sync/registry.json", json.dumps(COPIES))
        self.write("kamma/improve/log.md", "# Log\n")
        self.write("tools/a.py", "one = 1\n")
        self.commit()

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True
        ).stdout.strip()

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def commit(self, message: str = "x") -> None:
        self.git("add", "-A")
        user = [
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@t",
            "-c",
            "commit.gpgsign=false",
        ]
        self.git(*user, "commit", "-q", "-m", message)

    def change(self, path: str, text: str) -> str:
        """Write and commit a file; return its new version."""
        self.write(path, text)
        self.commit()
        return self.version(path)

    def version(self, path: str = "tools/a.py") -> str:
        return self.git("rev-parse", f"HEAD:{path}")[:10]

    def log(self, line: str) -> None:
        with (self.root / "kamma/improve/log.md").open("a", encoding="utf-8") as file:
            file.write(f"{line}\n")

    def suggest(
        self,
        path: str,
        *lines: str,
        patches: tuple[str, ...] = ("patch",),
        text: str = "",
    ) -> None:
        """Save a suggestion with these header lines and patch files."""
        stem = f"kamma/improve/suggestions/{path.replace('/', '__')}"
        self.write(
            f"{stem}.md", "\n".join([f"# {path}", "", *lines, "", f"## Text\n{text}\n"])
        )
        for ending in patches:
            self.write(f"{stem}.{ending}", "patch\n")

    def waiting(self) -> list[str]:
        return [script.path for script in read_state(self.root).waiting]

    def saved(self) -> list[str]:
        return [suggestion.path for suggestion in read_state(self.root).saved]

    def next(self) -> list[str]:
        return audit_status.next_lines(self.root, read_state(self.root))

    def status(self) -> list[str]:
        return audit_status.status_lines(read_state(self.root))

    def suggestions(self) -> list[str]:
        return audit_status.suggestion_lines(read_state(self.root))


def header(version: str, **changed: str) -> list[str]:
    """The header lines of a harmless change, with some of them changed or, if empty, left out."""
    lines = {
        "Version": version,
        "Kind": "change",
        "Summary": "Better.",
        "Behaviour": "same",
        "Live_run": "none",
    } | changed
    return [
        f"{key.replace('_', ' ')}: {value}" for key, value in lines.items() if value
    ]


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    return Repo(tmp_path)


def test_own_scripts(repo: Repo) -> None:
    repo.write("db_tests/test_words.py", "x = 1\n")
    repo.write("kamma/improve/scripts/tool.py", "x = 1\n")
    repo.write("scripts/own/run.sh", "ls\n")
    repo.write("scripts/own/tool", "#!/bin/bash\nls\n")
    repo.write("scripts/own/readme", "text\n")
    repo.write("tests/check_all.py", "x = 1\n")
    repo.write("tools/empty.py", "\n")
    repo.write("tools/notes.md", "text\n")
    repo.commit()
    repo.write("scripts/own/not_in_git.py", "x = 1\n")
    paths = [script.path for script in read_state(repo.root).scripts]
    assert paths == [
        "db_tests/test_words.py",
        "kamma/improve/scripts/tool.py",
        "scripts/own/run.sh",
        "scripts/own/tool",
        "tests/check_all.py",
        "tools/a.py",
    ]


@pytest.mark.parametrize(
    "path",
    [
        "tools/upstream.py",
        "tools/copy_ru.py",
        "exporter/sbs_pages/page.py",
        "tests/conftest.py",
        "tests/test_all.py",
        "tests/tools/test_a.py",
        "archive/old.py",
        "scripts/archive/old.sh",
        "kamma/archive/20260101_x/old.py",
        "kamma/threads/20270101_x/draft.py",
    ],
)
def test_scripts_that_are_not_reviewed(repo: Repo, path: str) -> None:
    """From upstream, also if changed here; copies of upstream scripts; tests; old files and drafts."""
    repo.change(path, "changed = 1\n")
    assert repo.waiting() == ["tools/a.py"]


def test_new_upstream_script_during_a_sync(repo: Repo) -> None:
    """It is committed here before the accepted upstream commit moves on."""
    repo.git("checkout", "-q", "--detach", "HEAD~1")
    repo.change("tools/new.py", "x = 1\n")
    repo.git("update-ref", "refs/remotes/upstream/main", "HEAD")
    repo.git("checkout", "-q", "-")
    repo.change("tools/new.py", "x = 1\n")
    assert repo.waiting() == ["tools/a.py"]


def test_script_waits_until_its_version_is_logged(repo: Repo) -> None:
    assert repo.waiting() == ["tools/a.py"]
    assert "Audited before: never" in repo.next()
    first = repo.version()
    repo.log(f"2027-01-05 | tools/a.py | passed | clean | {first}")
    assert repo.waiting() == []
    assert repo.next() == ["Nothing waits."]
    second = repo.change("tools/a.py", "two = 2\n")
    assert repo.next() == [
        "Script: tools/a.py",
        f"Version: {second}",
        f"Audited before: {first}",
        "Lines: 1",
        "Name: tools__a.py",
        "Waiting after this one: 0",
    ]


def test_lines_without_a_version_do_not_count(repo: Repo) -> None:
    repo.log("2026-07-01 | #12 tools/a.py | passed | clean")
    repo.log(f"2026-07-01 | #12 tools/a.py | passed | clean | {repo.version()}")
    repo.log("2027-01-05 | tools/a.py | kept | still used | -")
    assert repo.waiting() == ["tools/a.py"]


def test_note_may_contain_the_separator(repo: Repo) -> None:
    repo.log(f"2027-01-05 | tools/a.py | passed | a | b | {repo.version()}")
    assert repo.waiting() == []


def test_going_back_to_an_audited_version(repo: Repo) -> None:
    repo.log(f"2027-01-05 | tools/a.py | passed | first | {repo.version()}")
    second = repo.change("tools/a.py", "two = 2\n")
    repo.log(f"2027-01-06 | tools/a.py | passed | second | {second}")
    repo.change("tools/a.py", "one = 1\n")
    assert repo.waiting() == []


@pytest.mark.parametrize("how", ["changed", "staged", "deleted"])
def test_script_in_work_is_left_out(repo: Repo, how: str) -> None:
    if how == "deleted":
        (repo.root / "tools/a.py").unlink()
    else:
        repo.write("tools/a.py", "two = 2\n")
    if how == "staged":
        repo.git("add", "tools/a.py")
    assert repo.waiting() == []
    assert "In work, left out: tools/a.py" in repo.status()


def test_deleted_script_without_an_ending_is_in_work(repo: Repo) -> None:
    version = repo.change("tools/run", "#!/bin/sh\ntrue\n")
    repo.write(
        "kamma/improve/suggestions/tools__run.md",
        f"Version: {version}\nKind: archive\nSummary: s\n",
    )
    (repo.root / "tools/run").unlink()
    assert "In work, left out: tools/run" in repo.status()
    assert not any(line.startswith("Leftover") for line in repo.status())


def test_suggestion_holds_only_the_version_it_was_made_for(repo: Repo) -> None:
    repo.suggest("tools/a.py", *header(repo.version()))
    assert (repo.saved(), repo.waiting()) == (["tools/a.py"], [])
    repo.change("tools/a.py", "two = 2\n")
    assert (repo.saved(), repo.waiting()) == ([], ["tools/a.py"])
    assert "Older suggestion: kamma/improve/suggestions/tools__a.py.md" in repo.next()
    assert "Back to the audit: tools/a.py (the script has changed)" in repo.status()


@pytest.mark.parametrize("patches", [("patch",), ()])
def test_failed_suggestion_goes_back_to_the_audit(
    repo: Repo, patches: tuple[str, ...]
) -> None:
    """Also without its patches: the audit deletes them before it writes new ones."""
    repo.suggest("tools/a.py", *header("failed"), patches=patches)
    assert (repo.saved(), repo.waiting()) == ([], ["tools/a.py"])
    assert "Older suggestion: kamma/improve/suggestions/tools__a.py.md" in repo.next()
    assert repo.status()[2:] == ["Back to the audit: tools/a.py (came back)"]


def test_untested_suggestion_is_neither_offered_nor_reviewed_again(repo: Repo) -> None:
    lines = header(repo.version(), Tested="no, 0123456789")
    repo.suggest("tools/a.py", *lines, patches=())
    assert (repo.saved(), repo.waiting()) == ([], [])
    assert repo.status()[2:] == ["Not tested yet: tools/a.py"]
    assert repo.next() == ["Nothing waits.", "Not tested yet: 1"]
    assert repo.suggestions() == ["No suggestion waits."]
    repo.change("scripts/own/b.py", "x = 1\n")
    assert repo.next()[-2:] == ["Waiting after this one: 0", "Not tested yet: 1"]
    repo.change("tools/a.py", "two = 2\n")
    assert repo.waiting() == ["scripts/own/b.py", "tools/a.py"]
    assert repo.status()[2:] == [
        "Back to the audit: tools/a.py (the script has changed)"
    ]


def test_tested_suggestion_is_offered(repo: Repo) -> None:
    repo.suggest("tools/a.py", *header(repo.version(), Tested="yes"))
    assert (repo.saved(), repo.waiting()) == (["tools/a.py"], [])


def test_scripts_that_were_never_audited_come_first(repo: Repo) -> None:
    version = repo.change("scripts/own/b.py", "x = 1\n")
    repo.log(f"2027-01-05 | scripts/own/b.py | passed | clean | {version}")
    repo.change("scripts/own/b.py", "x = 2\n")
    assert repo.waiting() == ["tools/a.py", "scripts/own/b.py"]


def test_scripts_of_the_first_cycle_come_after_the_new_ones(repo: Repo) -> None:
    """tools/a.py would be the first by name without the log; its old review counts only for the order."""
    version = repo.change("scripts/own/b.py", "x = 1\n")
    repo.log(f"2027-01-05 | scripts/own/b.py | passed | clean | {version}")
    repo.change("scripts/own/b.py", "x = 2\n")
    repo.change("tools/z.py", "x = 1\n")
    repo.log("2026-07-01 | #12 tools/a.py | passed | clean")
    repo.log("2026-07-01 | #13 | tools/z.py | no line of this form")
    assert repo.waiting() == ["tools/z.py", "tools/a.py", "scripts/own/b.py"]
    assert (
        "Scripts waiting for the audit: 3 (3 lines), 1 never reviewed, 1 from the first cycle"
        in repo.status()
    )


def test_exactly_applied_suggestion_is_audited(repo: Repo) -> None:
    repo.suggest(
        "tools/a.py", *header(repo.version()), patches=("patch", "tests.patch")
    )
    result = repo.change("tools/a.py", "better = 1\n")
    repo.log(f"2027-01-05 | tools/a.py | suggested | Better. | {result}")
    state = read_state(repo.root)
    assert (state.waiting, state.saved) == ([], [])
    folder = "kamma/improve/suggestions/tools__a.py"
    assert state.leftover == [
        f"{folder}.md",
        f"{folder}.patch",
        f"{folder}.tests.patch",
    ]


def test_further_edit_puts_the_script_back(repo: Repo) -> None:
    result = repo.change("tools/a.py", "better = 1\n")
    repo.log(f"2027-01-05 | tools/a.py | suggested | Better. | {result}")
    repo.change("tools/a.py", "better = 1\nmore = 2\n")
    assert repo.waiting() == ["tools/a.py"]


def test_audited_before_is_a_version_the_script_had(repo: Repo) -> None:
    first = repo.version()
    repo.log(f"2027-01-05 | tools/a.py | passed | clean | {first}")
    repo.log("2027-01-06 | tools/a.py | suggested | never applied | 0123456789")
    repo.change("tools/a.py", "two = 2\n")
    assert f"Audited before: {first}" in repo.next()


def test_never_applied_suggestion_is_no_audited_version(repo: Repo) -> None:
    repo.log("2027-01-06 | tools/a.py | suggested | never applied | 0123456789")
    assert "Audited before: never" in repo.next()


@pytest.mark.parametrize(
    ("changed", "patches", "reason"),
    [
        ({"Kind": "idea"}, ("patch",), 'the line "Kind:" must be change or archive'),
        ({"Kind": ""}, ("patch",), 'the line "Kind:" must be change or archive'),
        ({"Version": ""}, ("patch",), 'no line "Version:"'),
        ({"Summary": ""}, ("patch",), 'no line "Summary:"'),
        ({"Behaviour": ""}, ("patch",), 'no line "Behaviour:"'),
        ({"Live_run": ""}, ("patch",), 'no line "Live run:"'),
        (
            {"Live_run": "perhaps"},
            ("patch",),
            'the line "Live run:" must begin with none, run, ask, never',
        ),
        ({}, (), "no file tools__a.py.patch"),
        ({"Option_A": "other way"}, ("patch",), "no file tools__a.py.A.patch"),
    ],
)
def test_invalid_suggestion_is_named(
    repo: Repo, changed: dict[str, str], patches: tuple[str, ...], reason: str
) -> None:
    repo.suggest("tools/a.py", *header(repo.version(), **changed), patches=patches)
    assert (repo.saved(), repo.waiting()) == ([], ["tools/a.py"])
    file = "kamma/improve/suggestions/tools__a.py.md"
    assert f"Invalid: {file}: {reason}" in repo.status()


def test_archive_needs_only_version_and_summary(repo: Repo) -> None:
    lines = header(repo.version(), Kind="archive", Behaviour="", Live_run="")
    repo.suggest("tools/a.py", *lines, patches=())
    assert repo.saved() == ["tools/a.py"]


def test_only_lines_above_the_first_section_count(repo: Repo) -> None:
    repo.suggest(
        "tools/a.py", *header(repo.version()), text="Kind: archive\nVersion: failed"
    )
    assert repo.suggestions()[0] == "Ready"


def test_files_without_a_script_are_leftover(repo: Repo) -> None:
    repo.write("kamma/improve/suggestions/tools__gone.py.md", "# tools/gone.py\n")
    repo.write("kamma/improve/suggestions/.DS_Store", "x")
    gone = "kamma/improve/suggestions/tools__gone.py.md"
    assert read_state(repo.root).leftover == [gone]
    assert f"Leftover: {gone}" in repo.status()


def test_name_with_underscores_finds_its_script(repo: Repo) -> None:
    version = repo.change("scripts/own/__init__.py", "x = 1\n")
    repo.suggest("scripts/own/__init__.py", *header(version))
    assert repo.saved() == ["scripts/own/__init__.py"]


def test_list_for_the_owner(repo: Repo) -> None:
    for name in ("approved", "archive", "ask", "behaviour", "option", "ready"):
        repo.write(f"scripts/own/{name}.py", f"x = '{name}'\n")
    repo.commit()
    changed: dict[str, dict[str, str]] = {
        "approved": {"Approved": "2027-01-05, option A", "Option_A": "other way"},
        "archive": {"Kind": "archive"},
        "ask": {"Live_run": "ask, writes to Anki"},
        "behaviour": {"Behaviour": "stops at a missing file"},
        "option": {"Option_A": "other way"},
        "ready": {"Live_run": "run, writes temp/x.csv"},
    }
    for name, lines in changed.items():
        path = f"scripts/own/{name}.py"
        both = ("patch", "A.patch")
        repo.suggest(path, *header(repo.version(path), **lines), patches=both)
    assert repo.suggestions() == [
        "Approved, not applied yet",
        "  1. scripts/own/approved.py: Better.",
        "     Approved: 2027-01-05, option A",
        "     Option A: other way",
        "Ready",
        "  2. scripts/own/ready.py: Better.",
        "     Live run: run, writes temp/x.csv",
        "Needs your decision",
        "  3. scripts/own/ask.py: Better.",
        "     Live run: ask, writes to Anki",
        "  4. scripts/own/behaviour.py: Better.",
        "     Behaviour: stops at a missing file",
        "  5. scripts/own/option.py: Better.",
        "     Option A: other way",
        "Archive",
        "  6. scripts/own/archive.py: Better.",
    ]
    assert repo.status()[0] == "Saved suggestions: 6 (1 approved, not applied yet)"


def test_list_names_a_script_in_work(repo: Repo) -> None:
    repo.suggest("tools/a.py", *header(repo.version()))
    repo.write("tools/a.py", "one = 3\n")
    assert repo.suggestions() == [
        "Ready",
        "  1. tools/a.py: Better.",
        "     In work: the script has changes that are not committed",
    ]


def test_ideas_are_shown_after_the_suggestions(repo: Repo) -> None:
    repo.suggest("tools/a.py", *header(repo.version()))
    first = "2027-01-05, tools/a.py: share the reader with tools/b.py"
    second = "2027-01-05, tools/c.sh: the same fault as in tools/a.py"
    repo.write("kamma/improve/ideas.md", f"# Ideas\n\n- {first}\n- {second}\n")
    assert repo.status()[2] == "Ideas for later: 2"
    assert repo.suggestions() == [
        "Ready",
        "  1. tools/a.py: Better.",
        "Ideas for later (nothing to approve here)",
        f"  2. {first}",
        f"  3. {second}",
    ]


def test_ideas_without_a_suggestion(repo: Repo) -> None:
    repo.write("kamma/improve/ideas.md", "- 2027-01-05, tools/a.py: an idea\n")
    assert repo.suggestions() == [
        "No suggestion waits.",
        "Ideas for later (nothing to approve here)",
        "  1. 2027-01-05, tools/a.py: an idea",
    ]


HINT = " (recommended: /pipeline-improvement improve; nothing has to wait for it)"


@pytest.mark.parametrize(
    ("lessons", "line"),
    [
        (["one"] * 4, "Lessons about this skill: 4"),
        (["one"] * 5, f"Lessons about this skill: 5{HINT}"),
        (["one"] * 6, f"Lessons about this skill: 6{HINT}"),
        (["one", "two, again 2027-01-05"], "Lessons about this skill: 3"),
        (
            ["one, again 2027-01-05, again 2027-01-06"] * 2,
            f"Lessons about this skill: 6{HINT}",
        ),
        (["it failed again"] * 4, "Lessons about this skill: 4"),
        (["**Serious**, one"], f"Lessons about this skill: 1, 1 serious{HINT}"),
        (["one", "serious, two"], f"Lessons about this skill: 2, 1 serious{HINT}"),
    ],
)
def test_lessons_are_counted(repo: Repo, lessons: list[str], line: str) -> None:
    items = "".join(f"- {lesson}\n" for lesson in lessons)
    repo.write("kamma/improve/lessons.md", f"# Lessons\n\n{items}")
    assert repo.status()[2:] == [line]


def test_lessons_stop_nothing(repo: Repo) -> None:
    repo.change("tools/b.py", "x = 1\n")
    repo.suggest("tools/a.py", *header(repo.version()))
    before = (repo.waiting(), repo.next(), repo.suggestions())
    assert before[0] == ["tools/b.py"]
    repo.write("kamma/improve/lessons.md", "- serious, one\n" * 9)
    assert (repo.waiting(), repo.next(), repo.suggestions()) == before


def change_skill(repo: Repo, file: str, message: str) -> str:
    """Commit a change of this file of the skill; return the short name of the commit."""
    path = repo.root / file
    old = path.read_text(encoding="utf-8") if path.is_file() else ""
    repo.write(file, f"{old}more\n")
    repo.commit(message)
    return repo.git("rev-parse", "--short", "HEAD")


GUIDE = "kamma/improve/apply.md"
SENT = "improve\n\nSibling: sent"


def test_forgotten_changes_of_the_skill_are_named(repo: Repo) -> None:
    change_skill(repo, GUIDE, "before the rule")
    assert audit_status.sibling_lines(repo.root) == []
    change_skill(repo, GUIDE, SENT)
    change_skill(repo, GUIDE, "improve\n\nSibling: nothing, only for this repo")
    change_skill(repo, "kamma/improve/log.md", "no change of the skill")
    change_skill(repo, "kamma/improve/lessons.md", "no change of the skill")
    change_skill(repo, "tools/a.py", "no change of the skill")
    assert audit_status.sibling_lines(repo.root) == []
    first = change_skill(repo, GUIDE, "forgotten guide")
    second = change_skill(repo, "kamma/improve/scripts/x.py", "forgotten program")
    assert audit_status.sibling_lines(repo.root) == [
        f"Not passed on to the other skill: {first} forgotten guide",
        f"Not passed on to the other skill: {second} forgotten program",
    ]


def test_forgotten_change_is_settled_by_a_later_commit(repo: Repo) -> None:
    change_skill(repo, GUIDE, SENT)
    first = change_skill(repo, GUIDE, "forgotten")
    change_skill(repo, "kamma/improve/log.md", f"audit\n\nSibling: sent, also {first}")
    assert audit_status.sibling_lines(repo.root) == []


def test_what_waits_in_the_other_skill(tmp_path: Path) -> None:
    (tmp_path / "dpd-db").mkdir()
    repo = Repo(tmp_path / "dpd-db")
    change_skill(repo, GUIDE, SENT)
    late = change_skill(repo, GUIDE, "passed on, not recorded yet")
    other = "../dpd-pali-courses/kamma/improve/lessons.md"
    repo.write(
        other,
        "# Lessons\n\n- 2027-01-05, guide.md, Apply: its own, not from dpd-db\n"
        f"- 2027-01-05, from dpd-db {late}, adapt: one\n"
        "- 2027-01-05, from dpd-db 1234567, answer to 89abcde: dropped, two\n",
    )
    assert audit_status.sibling_lines(repo.root) == ["Waiting in the other skill: 2"]
    repo.write(other, "# Lessons\n")
    assert audit_status.sibling_lines(repo.root) == [
        f"Not passed on to the other skill: {late} passed on, not recorded yet"
    ]


def test_nothing_to_do(repo: Repo) -> None:
    repo.log(f"2027-01-05 | tools/a.py | passed | clean | {repo.version()}")
    assert not (repo.root / "kamma/improve/suggestions").exists()
    assert repo.status() == [
        "Saved suggestions: 0",
        "Scripts waiting for the audit: 0 (0 lines)",
    ]
    assert repo.next() == ["Nothing waits."]
    assert repo.suggestions() == ["No suggestion waits."]
