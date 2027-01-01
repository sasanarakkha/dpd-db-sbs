"""List the files that a chain of work uses, from its first files on, and our scripts outside of it."""

import argparse
import ast
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from kamma.improve.scripts.audit_status import (
    ACCEPTED,
    NOT_REVIEWED,
    REGISTRY,
    REPO_ROOT,
    TEST_FILE,
    git_output,
    own_scripts,
)

WORD = re.compile(r"[\w./-]+")
# A name without a folder counts only where a command can begin.
COMMAND = re.compile(r"(?:^|&&|[;|(]|\b(?:run:|bash|exec|then|do)\s)\s*([\w-]+)")
SHELL = (".sh", ".yml", ".yaml", "")


@dataclass
class Step:
    path: str
    owner: str
    lines: int
    named_by: list[str] = field(default_factory=list)


class Files:
    """The files in git, and who they belong to."""

    def __init__(self, root: Path) -> None:
        self.root = root
        listed = git_output(root, "ls-files", "-z").split("\0")
        self.all = {path for path in listed if path and (root / path).is_file()}
        self.own = {script.path for script in own_scripts(root)}
        accepted = json.loads((root / ACCEPTED).read_text(encoding="utf-8"))
        sha = accepted["last_accepted_upstream_sha"]
        names = git_output(root, "ls-tree", "-r", "-z", "--name-only", sha)
        registry = json.loads((root / REGISTRY).read_text(encoding="utf-8"))
        self.copies = tuple(
            path
            for key in registry
            if key.endswith("_copies")
            for path in registry[key]
        )
        self.upstream = {*names.split("\0")}
        # A command of ours without a folder, as `dpd-build-db`. Ambiguous names are left out.
        by_name: dict[str, list[str]] = {}
        for path in self.own:
            by_name.setdefault(Path(path).name, []).append(path)
        self.commands = {
            name: paths[0] for name, paths in by_name.items() if len(paths) == 1
        }

    def owner(self, path: str) -> str:
        if path in self.upstream:
            return "upstream"
        folders = tuple(copy for copy in self.copies if copy.endswith("/"))
        return "copy" if path in self.copies or path.startswith(folders) else "own"

    def expand(self, entry: str) -> list[str]:
        """A file, or all our scripts in a folder."""
        if entry in self.all:
            return [entry]
        folder = entry.rstrip("/") + "/"
        found = sorted(path for path in self.own if path.startswith(folder))
        if not found:
            raise SystemExit(
                f"Not in git, or a folder without a script of ours: {entry}"
            )
        return found

    def used_by(self, path: str) -> list[str]:
        """The files of this repo that a script or workflow starts or imports, in its order."""
        text = (self.root / path).read_text(encoding="utf-8", errors="replace")
        if path.endswith(".py"):
            return self._used_by_python(text)
        if Path(path).suffix not in SHELL:
            return []
        found: list[str] = []
        for line in text.splitlines():
            if line.lstrip().startswith("#"):
                continue
            starts = {match[1] for match in COMMAND.finditer(line)}
            for word in WORD.findall(line):
                found += self._named_in(self._without_variable(word))
                if word in starts and word in self.commands:
                    found.append(self.commands[word])
        return found

    def _without_variable(self, word: str) -> str:
        """`PROJECT_DIR/tools/ask.py`, from "$PROJECT_DIR/tools/ask.py", is tools/ask.py."""
        path = word.rstrip(".")
        while "/" in path:
            if path in self.all:
                return path
            path = path.partition("/")[2]
        return word

    def _named_in(self, text: str) -> list[str]:
        found: list[str] = []
        for word in WORD.findall(text):
            path = word.removeprefix("./").rstrip(".")
            module = f"{path.replace('.', '/')}.py"
            if path in self.all:
                found.append(path)
            elif "." in path and module in self.all:  # python -m tools.version
                found.append(module)
        return [path for path in found if Path(path).suffix in (*SHELL, ".py", ".go")]

    def _used_by_python(self, text: str) -> list[str]:
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return []
        comments = {
            id(node.value)
            for node in ast.walk(tree)
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        }
        found: list[str] = []
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
                names += [f"{node.module}.{alias.name}" for alias in node.names]
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                if id(node) not in comments:
                    found += self._named_in(node.value)
            modules = (f"{name.replace('.', '/')}.py" for name in names)
            found += [module for module in modules if module in self.all]
        return found


def walk(files: Files, entries: list[str]) -> dict[str, Step]:
    """Follow the chain. Python files of upstream are named, but not followed."""
    steps: dict[str, Step] = {}
    waiting = [(path, "start") for entry in entries for path in files.expand(entry)]
    while waiting:
        path, named_by = waiting.pop(0)
        if path in steps:
            if named_by not in steps[path].named_by:
                steps[path].named_by.append(named_by)
            continue
        if TEST_FILE.fullmatch(path) or path.startswith(NOT_REVIEWED):
            continue
        text = (files.root / path).read_text(encoding="utf-8", errors="replace")
        owner = files.owner(path)
        steps[path] = Step(path, owner, len(text.splitlines()), [named_by])
        if owner != "upstream" or not path.endswith((".py", ".go")):
            waiting += [(used, path) for used in files.used_by(path) if used != path]
    return steps


def chain_lines(steps: dict[str, Step]) -> list[str]:
    lines: list[str] = []
    for step in steps.values():
        first, *others = step.named_by
        more = f" and {len(others)} more" if others else ""
        lines.append(f"{step.owner} | {step.path} | {step.lines} | {first}{more}")
    return ["owner | file | lines | named by", *lines]


def rest_lines(files: Files, steps: dict[str, Step]) -> list[str]:
    rest = sorted(files.own - steps.keys())
    return [f"Our scripts outside these chains: {len(rest)}", *rest]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "entries", nargs="+", help="first files or folders of the chain"
    )
    parser.add_argument(
        "--rest",
        action="store_true",
        help="only our scripts that the chain never reaches",
    )
    args = parser.parse_args()
    files = Files(REPO_ROOT)
    steps = walk(files, args.entries)
    print("\n".join(rest_lines(files, steps) if args.rest else chain_lines(steps)))


if __name__ == "__main__":
    main()
