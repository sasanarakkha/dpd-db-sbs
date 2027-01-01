"""Whole-skill smoke test for pipeline-improvement rewrite."""

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent

BANNED_TERMS = ["subagent", "Haiku", "delegate"]
BANNED_PATTERNS = ["model:"]  # treated as substring (case-insensitive already covered)
SCRIPT_COMMANDS = [
    "archive_check.py",
    "second_opinion.py",
    "precommit_gate.py",
]
PARTS = [
    "audit.md",
    "apply.md",
    "project.md",
    "improve.md",
    "scripts/audit_status.py",
]


@pytest.fixture
def claude_redirect() -> str:
    return (REPO_ROOT / ".claude/commands/pipeline-improvement.md").read_text(
        encoding="utf-8"
    )


@pytest.fixture
def opencode_redirect() -> str:
    return (REPO_ROOT / ".opencode/commands/pipeline-improvement.md").read_text(
        encoding="utf-8"
    )


@pytest.fixture
def pipeline_content() -> str:
    return (REPO_ROOT / "kamma/improve/pipeline.md").read_text(encoding="utf-8")


@pytest.fixture
def audit_content() -> str:
    return (REPO_ROOT / "kamma/improve/audit.md").read_text(encoding="utf-8")


@pytest.fixture
def apply_content() -> str:
    return (REPO_ROOT / "kamma/improve/apply.md").read_text(encoding="utf-8")


@pytest.fixture
def project_content() -> str:
    return (REPO_ROOT / "kamma/improve/project.md").read_text(encoding="utf-8")


class TestThinRedirects:
    def test_claude_redirect_points_to_pipeline(self, claude_redirect: str) -> None:
        assert "kamma/improve/pipeline.md" in claude_redirect

    def test_claude_redirect_is_thin(self, claude_redirect: str) -> None:
        assert len(claude_redirect.splitlines()) <= 10

    def test_claude_redirect_no_old_paths(self, claude_redirect: str) -> None:
        assert "pipeline-improvement-queue.md" not in claude_redirect
        assert "pipeline-improvement-log.md" not in claude_redirect

    def test_opencode_redirect_points_to_pipeline(self, opencode_redirect: str) -> None:
        assert "kamma/improve/pipeline.md" in opencode_redirect

    def test_opencode_redirect_is_thin(self, opencode_redirect: str) -> None:
        assert len(opencode_redirect.splitlines()) <= 10

    def test_opencode_redirect_no_old_paths(self, opencode_redirect: str) -> None:
        assert "pipeline-improvement-queue.md" not in opencode_redirect
        assert "pipeline-improvement-log.md" not in opencode_redirect


class TestCanonicalPathsExist:
    def test_queue_is_gone(self) -> None:
        assert not (REPO_ROOT / "kamma/improve/queue.md").exists()

    @pytest.mark.parametrize("part", PARTS)
    def test_part_exists(self, part: str) -> None:
        assert (REPO_ROOT / "kamma/improve" / part).exists()

    def test_log_exists(self) -> None:
        assert (REPO_ROOT / "kamma/improve/log.md").exists()

    def test_pipeline_exists(self) -> None:
        assert (REPO_ROOT / "kamma/improve/pipeline.md").exists()


class TestPipelineReferences:
    @pytest.mark.parametrize("part", PARTS)
    def test_references_part(self, pipeline_content: str, part: str) -> None:
        assert f"kamma/improve/{part}" in pipeline_content

    def test_references_log_path(self, pipeline_content: str) -> None:
        assert "kamma/improve/log.md" in pipeline_content

    def test_references_archive_check(self, pipeline_content: str) -> None:
        assert "archive_check.py" in pipeline_content

    def test_references_second_opinion(self, pipeline_content: str) -> None:
        assert "second_opinion.py" in pipeline_content

    def test_references_precommit_gate(self, pipeline_content: str) -> None:
        assert "precommit_gate.py" in pipeline_content


class TestChains:
    def test_first_files_exist(self, project_content: str) -> None:
        table = project_content.split("\n## The chains\n")[1].split("\n## ")[0]
        rows = [line for line in table.splitlines() if line.startswith("| `")]
        files = [file for row in rows for file in row.split("`")[3].split()]
        assert len(rows) == 7
        assert [file for file in files if not (REPO_ROOT / file).exists()] == []

    def test_overview_names_every_chain(
        self, project_content: str, pipeline_content: str
    ) -> None:
        table = project_content.split("\n## The chains\n")[1].split("\n## ")[0]
        names = [
            line.split("`")[1] for line in table.splitlines() if line.startswith("| `")
        ]
        overview = pipeline_content.split("\n## Which part to follow\n")[0]
        assert f"({', '.join(names)})" in overview

    def test_question_stands_before_the_steps(self, project_content: str) -> None:
        question = project_content.index("\n## Ask first: which part?\n")
        assert question < project_content.index("\n## The steps\n")


class TestHelpers:
    """Only the audit gives work to helpers. For small steps they cost more than they save."""

    @pytest.mark.parametrize("term", ["subagent", "haiku", "model:", "delegate"])
    def test_other_parts_have_none(
        self, pipeline_content: str, apply_content: str, term: str
    ) -> None:
        assert term not in f"{pipeline_content}\n{apply_content}".lower()

    @pytest.mark.parametrize("helper", ["Sonnet", "Opus"])
    def test_audit_sets_their_effort(self, audit_content: str, helper: str) -> None:
        assert f"| {helper}, effort medium |" in audit_content

    @pytest.mark.parametrize("helper", ["Sonnet", "Opus"])
    def test_project_sets_their_effort(self, project_content: str, helper: str) -> None:
        assert f"| {helper}, effort medium |" in project_content


class TestOverview:
    """The owner does not have to remember the options or which model fits."""

    @pytest.fixture
    def overview(self, pipeline_content: str) -> str:
        return pipeline_content.split("\n## Overview for the owner\n")[1].split(
            "\n## "
        )[0]

    @pytest.mark.parametrize(
        ("option", "recommended"),
        [
            ("`/pipeline-improvement`", "Fast: Sonnet (medium)"),
            ("`/pipeline-improvement`, nothing saved", "Pro: Opus (max)"),
            ("`/pipeline-improvement audit 5`", "Pro: Opus (max)"),
            ("`/pipeline-improvement project`", "Pro: Opus (max)"),
            ("`/pipeline-improvement improve`", "Pro: Opus (medium)"),
        ],
    )
    def test_each_option_names_its_model(
        self, overview: str, option: str, recommended: str
    ) -> None:
        rows = [line for line in overview.splitlines() if f"| {option} |" in line]
        assert len(rows) == 1
        assert rows[0].endswith(f"| {recommended} |")

    def test_stands_before_the_choice_of_the_part(self, pipeline_content: str) -> None:
        assert pipeline_content.index(
            "\n## Overview for the owner\n"
        ) < pipeline_content.index("\n## Which part to follow\n")

    def test_unavailable_model_is_only_named_to_forbid_it(self) -> None:
        guides = [REPO_ROOT / "kamma/improve/pipeline.md"]
        guides += [
            REPO_ROOT / "kamma/improve" / part for part in PARTS if part.endswith(".md")
        ]
        lines = [
            line
            for guide in guides
            for line in guide.read_text(encoding="utf-8").splitlines()
            if "fable" in line.lower()
        ]
        assert lines == ["Never recommend Fable: the owner does not have it."]


class TestLessons:
    """Every way of using the skill records what went wrong with the skill itself."""

    def test_rule_stands_in_the_part_that_everybody_reads(
        self, pipeline_content: str
    ) -> None:
        for_all = pipeline_content.split("\n## One by one", maxsplit=1)[0]
        assert "\n## Lessons about this skill\n" in for_all

    def test_wish_is_saved_first_and_done_now_only_on_request(
        self, pipeline_content: str
    ) -> None:
        rule = pipeline_content.split("\n## Lessons about this skill\n")[1]
        rule = " ".join(rule.split("\n## One by one")[0].split())
        assert rule.index("first suggest to save it") < rule.index('"do it now"')
        assert "steps 5 and 7 of `improve.md`" in rule

    def test_rejected_proposals_are_answered(self) -> None:
        guide = (REPO_ROOT / "kamma/improve/improve.md").read_text(encoding="utf-8")
        assert "answer to <their commit>: dropped, <why>" in guide
        assert "`Sibling: sent`" in guide
        assert "not sent back" not in guide

    def test_uncommitted_lesson_does_not_choose_the_part(
        self, pipeline_content: str
    ) -> None:
        commands = [
            line for line in pipeline_content.splitlines() if "git status" in line
        ]
        assert commands
        assert not any("lessons.md" in command for command in commands)

    def test_each_run_ends_with_it(
        self, pipeline_content: str, audit_content: str, apply_content: str
    ) -> None:
        one_by_one = pipeline_content.split("\n## One by one", maxsplit=1)[1]
        for part in (one_by_one, audit_content, apply_content):
            assert "lessons.md" in part


class TestNoOldPaths:
    @pytest.mark.parametrize("term", ["queue.md", "Pointer"])
    def test_no_queue_left(
        self, pipeline_content: str, audit_content: str, apply_content: str, term: str
    ) -> None:
        assert term not in f"{pipeline_content}\n{audit_content}\n{apply_content}"

    def test_pipeline_no_old_queue_path(self, pipeline_content: str) -> None:
        assert ".claude/pipeline-improvement-queue.md" not in pipeline_content

    def test_pipeline_no_old_log_path(self, pipeline_content: str) -> None:
        assert ".claude/pipeline-improvement-log.md" not in pipeline_content
