#!/usr/bin/env python3

"""Derive a sync thread's current stage from artifact presence and print the next command."""

import argparse
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from kamma.upstream_sync.scripts.sync_triage import is_localized_noop
from tools.printer import printer as pr

GUIDE_PATH = Path(__file__).resolve().parent.parent / "guide.md"
ACCEPTED_SYNC_PATH = Path(__file__).resolve().parent.parent / "accepted_sync.json"

HEADING_PATTERN = re.compile(r"^(#{1,6})\s")

SECTION_ANCHORS: dict[str, list[str]] = {
    "docs-track": ["## Docs Translation Track (async)"],
    "orchestration": [
        "## Commits",
        "## Iron Rule",
        "## Orchestration",
        "## Discussion Flag Protocol",
    ],
    "pull": ["#### Pull"],
}


@dataclass
class StageDescriptor:
    """Machine-readable description of a sync thread's current stage."""

    stage: str
    next_command: str
    owner: str
    dispatch: str
    gate_before: str | None
    gate_after: str | None
    reads: list[str]
    produces: list[str]
    stop_condition: str
    guide_anchor: str


def _sync_is_accepted(manifest_path: Path, accepted_sync_path: Path) -> bool:
    """Return True when accepted_sync.json already points at the manifest's target SHA."""
    if not manifest_path.exists() or not accepted_sync_path.exists():
        return False
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    accepted = json.loads(accepted_sync_path.read_text(encoding="utf-8"))
    to_sha = manifest.get("to_upstream_sha")
    return bool(to_sha) and accepted.get("last_accepted_upstream_sha") == to_sha


def _sync_commit_landed(thread_dir: Path) -> bool:
    """Return True once HEAD holds the pull's done marker, i.e. the Sync commit exists.

    The marker is written by execute_sync.py after the Pre-pull commit, so the first
    commit that can contain it is the Sync commit.
    """
    result = subprocess.run(
        ["git", "cat-file", "-e", "HEAD:./execute_sync_done.json"],
        cwd=thread_dir,
        capture_output=True,
        check=False,
    )
    return result.returncode == 0


def derive_stage(
    thread_dir: Path, accepted_sync_path: Path = ACCEPTED_SYNC_PATH
) -> StageDescriptor:
    """Derive the current stage descriptor for a sync thread.

    Off the fast path, `execute_sync.py` runs only after the user approves
    `dynamic_plan.md`, so a plan without `execute_sync_done.json` is still Stage 2. With
    `retrospective.md` present, the thread is "Closed" once `accepted_sync_path`
    already records the manifest's `to_upstream_sha`; otherwise it awaits finalize.

    Stage 3 becomes Stage 4 when the Sync commit lands (see `_sync_commit_landed`).
    """
    manifest_path = thread_dir / "prep_manifest.json"
    retrospective_path = thread_dir / "retrospective.md"
    dynamic_plan_path = thread_dir / "dynamic_plan.md"

    if retrospective_path.exists():
        if _sync_is_accepted(manifest_path, accepted_sync_path):
            return StageDescriptor(
                stage="Stage 4: Accepted (archive pending)",
                next_command="git mv the thread to kamma/archive/, then prepare the Close commit.",
                owner="ADVANCED",
                dispatch="self",
                gate_before=None,
                gate_after="Close commit",
                reads=["accepted_sync.json"],
                produces=["archived thread"],
                stop_condition="thread archived and Close commit prepared",
                guide_anchor="### Stage 4: Verification & After-sync",
            )
        return StageDescriptor(
            stage="Stage 4: Verification & After-sync (finalize)",
            next_command=f"uv run python3 kamma/upstream_sync/scripts/finalize_accepted_sync.py {thread_dir}",
            owner="ADVANCED",
            dispatch="self (one scripted command)",
            gate_before="Stage 4 acceptance (user says 'all is good, proceed')",
            gate_after="Close commit",
            reads=["retrospective.md"],
            produces=["accepted_sync.json (updated)"],
            stop_condition="finalize_accepted_sync.py completes",
            guide_anchor="### Stage 4: Verification & After-sync",
        )

    if not manifest_path.exists():
        return StageDescriptor(
            stage="Stage 1: Prep",
            next_command=f"uv run python3 kamma/upstream_sync/scripts/stage1.py {thread_dir}",
            owner="ADVANCED",
            dispatch="self (one scripted command)",
            gate_before=None,
            gate_after=None,
            reads=[],
            produces=["prep_report.md", "prep_manifest.json"],
            stop_condition="prep_manifest.json exists and blocker_paths/discuss_paths resolved",
            guide_anchor="### Stage 1: Prep",
        )

    manifest: dict[str, object] = json.loads(manifest_path.read_text(encoding="utf-8"))

    if (
        dynamic_plan_path.exists()
        and not (thread_dir / "execute_sync_done.json").exists()
    ):
        return StageDescriptor(
            stage="Stage 2: Analysis (plan drafted; pull not run)",
            next_command=(
                "Finish the plan and get user approval, land the Pre-pull commit, then run "
                f"uv run python3 kamma/upstream_sync/scripts/execute_sync.py {thread_dir}"
            ),
            owner="ADVANCED",
            dispatch="self",
            gate_before=None,
            gate_after="Plan approval, then Pre-pull commit",
            reads=["prep_manifest.json", "prep_report.md", "dynamic_plan.md"],
            produces=["dynamic_plan.md", "area_plans/", "execute_sync_done.json"],
            stop_condition="plan approved, Pre-pull commit landed, execute_sync.py completed",
            guide_anchor="### Stage 2: Analysis",
        )

    if dynamic_plan_path.exists() and _sync_commit_landed(thread_dir):
        return StageDescriptor(
            stage="Stage 4: Verification & After-sync",
            next_command="uv run python3 tests/check_shadow_modifications.py, then the user's manual verification",
            owner="ADVANCED",
            dispatch="self",
            gate_before="Sync commit",
            gate_after="Stage 4 acceptance (user says 'all is good, proceed')",
            reads=["dynamic_plan.md", "handoff.md"],
            produces=["reviewed_shadow_noops.json (updated)", "retrospective.md"],
            stop_condition="user accepted and retrospective.md written",
            guide_anchor="### Stage 4: Verification & After-sync",
        )

    if dynamic_plan_path.exists():
        return StageDescriptor(
            stage="Stage 3: Execution & Verification",
            next_command="Dispatch area_plans/ in dynamic_plan.md order, one executing agent at a time.",
            owner="ADVANCED",
            dispatch="sync-pro / sync-fast, as assigned in dynamic_plan.md",
            gate_before=None,
            gate_after="Sync commit",
            reads=["dynamic_plan.md", "area_plans/", "prep_manifest.json"],
            produces=["merged worktree", "handoff.md (updated)"],
            stop_condition="All items in dynamic_plan.md marked [x]",
            guide_anchor="### Stage 3: Execution & Verification",
        )

    if is_localized_noop(manifest):
        if (thread_dir / "execute_sync_done.json").exists():
            return StageDescriptor(
                stage="Fast-path (Stage 4: write retrospective + finalize)",
                next_command=(
                    "Prepare the Sync commit if it has not landed. After user verification, "
                    "write retrospective.md, then run "
                    f"uv run python3 kamma/upstream_sync/scripts/finalize_accepted_sync.py {thread_dir}"
                ),
                owner="ADVANCED",
                dispatch="self (one scripted command)",
                gate_before="Stage 4 acceptance",
                gate_after="Close commit",
                reads=["prep_manifest.json", "execute_sync_done.json"],
                produces=["retrospective.md", "accepted_sync.json (updated)"],
                stop_condition="finalize_accepted_sync.py completes",
                guide_anchor="### Stage 4: Verification & After-sync",
            )
        return StageDescriptor(
            stage="Fast-path (Stage 1 -> pull -> Stage 4)",
            next_command=f"uv run python3 kamma/upstream_sync/scripts/execute_sync.py {thread_dir}",
            owner="ADVANCED",
            dispatch="self (one scripted command)",
            gate_before="Pre-pull commit",
            gate_after="Sync commit",
            reads=["prep_manifest.json"],
            produces=["retrospective.md (via Stage 4)"],
            stop_condition="execute_sync.py completes and Stage 4 retrospective written",
            guide_anchor="### Stage 1: Prep",
        )

    return StageDescriptor(
        stage="Stage 2: Analysis",
        next_command="Analyse, resolve decisions with the user, then write dynamic_plan.md.",
        owner="ADVANCED",
        dispatch="self",
        gate_before=None,
        gate_after="Plan approval",
        reads=["prep_manifest.json", "prep_report.md"],
        produces=["dynamic_plan.md", "area_plans/"],
        stop_condition="dynamic_plan.md written and approved by user",
        guide_anchor="### Stage 2: Analysis",
    )


def extract_guide_section(guide_text: str, anchor: str) -> str:
    """Return the guide.md section starting at *anchor*, up to the next same-or-higher heading."""
    lines = guide_text.splitlines()
    anchor_index = next(
        (i for i, line in enumerate(lines) if line.strip() == anchor.strip()), None
    )
    if anchor_index is None:
        raise ValueError(f"guide_anchor not found in guide.md: {anchor!r}")

    heading_match = HEADING_PATTERN.match(lines[anchor_index])
    if heading_match is None:
        raise ValueError(f"guide_anchor is not a markdown heading: {anchor!r}")
    anchor_level = len(heading_match.group(1))

    end_index = len(lines)
    for i in range(anchor_index + 1, len(lines)):
        match = HEADING_PATTERN.match(lines[i])
        if match and len(match.group(1)) <= anchor_level:
            end_index = i
            break

    return "\n".join(lines[anchor_index:end_index]).strip() + "\n"


def print_stage_instructions(descriptor: StageDescriptor, guide_path: Path) -> int:
    """Print the guide.md section for the descriptor's stage; return an exit code."""
    guide_text = guide_path.read_text(encoding="utf-8")
    try:
        section = extract_guide_section(guide_text, descriptor.guide_anchor)
    except ValueError as exc:
        pr.red(str(exc))
        return 1
    print(section)
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("thread_dir", type=Path, nargs="?")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON instead of a human-readable summary.",
    )
    parser.add_argument(
        "--instructions",
        action="store_true",
        help="Print the guide.md section for the current stage instead of a summary.",
    )
    parser.add_argument(
        "--section",
        choices=sorted(SECTION_ANCHORS),
        help="Print a named guide.md section (e.g. an unnumbered track) instead of deriving a stage.",
    )
    args = parser.parse_args()

    if args.section is not None:
        guide_text = GUIDE_PATH.read_text(encoding="utf-8")
        try:
            section = "\n".join(
                extract_guide_section(guide_text, anchor)
                for anchor in SECTION_ANCHORS[args.section]
            )
        except ValueError as exc:
            pr.red(str(exc))
            sys.exit(1)
        print(section)
        return

    if args.thread_dir is None:
        parser.error("thread_dir is required unless --section is given")

    if not args.thread_dir.exists():
        pr.red(f"Thread directory not found at {args.thread_dir}")
        sys.exit(1)

    descriptor = derive_stage(args.thread_dir)

    if args.instructions:
        sys.exit(print_stage_instructions(descriptor, GUIDE_PATH))

    if args.json:
        print(json.dumps(asdict(descriptor), indent=2))
        return

    pr.tic()
    pr.green_title("sync_status.py")
    pr.summary("stage", descriptor.stage)
    pr.summary("next command", descriptor.next_command)
    pr.summary("owner", descriptor.owner)
    pr.summary("dispatch", descriptor.dispatch)
    pr.summary("gate before", descriptor.gate_before or "-")
    pr.summary("gate after", descriptor.gate_after or "-")
    pr.summary("reads", ", ".join(descriptor.reads) or "-")
    pr.summary("produces", ", ".join(descriptor.produces) or "-")
    pr.summary("stop condition", descriptor.stop_condition)
    pr.toc()


if __name__ == "__main__":
    main()
