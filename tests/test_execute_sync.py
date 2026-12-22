"""Verify automated upstream sync execution refuses unsafe repository states."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from kamma.upstream_sync.scripts.execute_sync import (
    GitContext,
    execute_sync,
    get_permanent_exclusions,
    get_run_specific_exclusions,
    resolve_target_sha,
    run_sync_assertions,
    validate_repo_relative_paths,
)
from kamma.upstream_sync.scripts.sync_schema import (
    AcceptedSyncState,
    ModifiedUpstreamEntry,
    RegistryData,
)

FULL_OLD_SHA = "a" * 40

_ACCEPTED_STATE = AcceptedSyncState(
    last_accepted_upstream_sha=FULL_OLD_SHA,
    last_accepted_upstream_date="2026-04-08",
    last_accepted_upstream_ref="upstream/main",
)

_REGISTRY_EMPTY = RegistryData(
    modified_upstream_files=[],
    russian_copies={},
    sbs_copies={},
    dps_copies={},
    tamil_copies={},
    inspired_by_upstream={},
    unique_paths=[],
    no_sync_files=[],
    skip_sync_patterns=[],
)


class TestExecuteSync(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.thread_dir = Path(self.test_dir) / "thread"
        self.thread_dir.mkdir()
        manifest_patcher = patch(
            "kamma.upstream_sync.scripts.execute_sync.load_prep_manifest",
            return_value=MagicMock(to_upstream_sha="newsha456"),
        )
        self.mock_load_manifest = manifest_patcher.start()
        self.addCleanup(manifest_patcher.stop)

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    @patch("subprocess.run")
    def test_git_context_init(self, mock_run):
        # Mock git rev-parse --abbrev-ref HEAD
        mock_rev_parse = MagicMock()
        mock_rev_parse.stdout = "sbs-ru\n"

        # Mock git status --porcelain
        mock_status = MagicMock()
        mock_status.stdout = "M file.py\n"

        mock_run.side_effect = [mock_rev_parse, mock_status]

        context = GitContext()
        self.assertEqual(context.original_branch, "sbs-ru")
        self.assertTrue(context.is_dirty)

    @patch("subprocess.run")
    def test_git_context_restore(self, mock_run):
        # Initial state
        mock_rev_parse_init = MagicMock()
        mock_rev_parse_init.stdout = "sbs-ru\n"
        mock_status_init = MagicMock()
        mock_status_init.stdout = ""

        # State during restore
        mock_rev_parse_current = MagicMock()
        mock_rev_parse_current.stdout = "as_upstream\n"

        # Calls:
        # 1. _get_current_branch (in __init__)
        # 2. _check_if_dirty (in __init__)
        # 3. _get_current_branch (in restore_original_state)
        # 4. subprocess.run(["git", "checkout", ...])
        mock_run.side_effect = [
            mock_rev_parse_init,
            mock_status_init,
            mock_rev_parse_current,
            MagicMock(),
        ]

        context = GitContext()
        context.restore_original_state()

        mock_run.assert_any_call(["git", "checkout", "sbs-ru"], check=False)

    def test_get_run_specific_exclusions_empty(self):
        # No file exists
        exclusions = get_run_specific_exclusions(str(self.thread_dir))
        self.assertEqual(exclusions, [])

    def test_get_run_specific_exclusions_with_file(self):
        exclusions_file = self.thread_dir / "run_exclusions.txt"
        exclusions_file.write_text(
            "path/to/file1\n# comment\npath/to/file2\n\n", encoding="utf-8"
        )

        exclusions = get_run_specific_exclusions(str(self.thread_dir))
        self.assertEqual(exclusions, ["path/to/file1", "path/to/file2"])

    def test_get_run_specific_exclusions_rejects_padded_path(self):
        exclusions_file = self.thread_dir / "run_exclusions.txt"
        exclusions_file.write_text("  path/to/file  \n", encoding="utf-8")

        with self.assertRaisesRegex(
            ValueError,
            "run-specific exclusions\\[0\\] must not contain surrounding whitespace",
        ):
            get_run_specific_exclusions(str(self.thread_dir))

    def test_get_run_specific_exclusions_rejects_unsafe_path(self):
        exclusions_file = self.thread_dir / "run_exclusions.txt"
        exclusions_file.write_text("../outside\n", encoding="utf-8")

        with self.assertRaisesRegex(
            ValueError,
            "run-specific exclusions\\[0\\] must stay inside the repository",
        ):
            get_run_specific_exclusions(str(self.thread_dir))

    def test_validate_repo_relative_paths_rejects_absolute_and_parent_paths(self):
        with self.assertRaisesRegex(
            ValueError, "test paths\\[0\\] must be a repo-relative path"
        ):
            validate_repo_relative_paths(["/tmp/outside"], "test paths")

        with self.assertRaisesRegex(
            ValueError, "test paths\\[0\\] must stay inside the repository"
        ):
            validate_repo_relative_paths(["../outside"], "test paths")

    def test_validate_repo_relative_paths_rejects_option_like_and_globs(self):
        with self.assertRaisesRegex(
            ValueError, "test paths\\[0\\] must not start with '-'"
        ):
            validate_repo_relative_paths(["--cached"], "test paths")

        with self.assertRaisesRegex(
            ValueError, "test paths\\[0\\] must not use git pathspec magic"
        ):
            validate_repo_relative_paths([":(glob)docs/**"], "test paths")

        with self.assertRaisesRegex(
            ValueError, "test paths\\[0\\] must not contain git pathspec metacharacters"
        ):
            validate_repo_relative_paths(["exporter/**/*.py"], "test paths")

    @patch("kamma.upstream_sync.scripts.execute_sync.load_registry")
    def test_get_permanent_exclusions(self, mock_load_registry):
        mock_load_registry.return_value = RegistryData(
            modified_upstream_files=[
                ModifiedUpstreamEntry(path="db/models.py", discuss=False),
                ModifiedUpstreamEntry(
                    path="exporter/goldendict/export_goldendict.py", discuss=False
                ),
            ],
            russian_copies={},
            sbs_copies={},
            dps_copies={},
            tamil_copies={},
            inspired_by_upstream={},
            unique_paths=[],
            no_sync_files=["infra/file1"],
            skip_sync_patterns=[],
        )

        exclusions = get_permanent_exclusions()
        self.assertIn("infra/file1", exclusions)
        self.assertIn("db/models.py", exclusions)
        self.assertIn("exporter/goldendict/export_goldendict.py", exclusions)
        self.assertEqual(len(exclusions), 3)

    @patch("kamma.upstream_sync.scripts.execute_sync.GitContext")
    def test_execute_sync_requires_thread_dir(self, mock_context_class):
        result = execute_sync(None)

        self.assertEqual(result, 1)
        mock_context_class.assert_not_called()

    @patch("kamma.upstream_sync.scripts.execute_sync.GitContext")
    def test_execute_sync_rejects_dirty_working_tree(self, mock_context_class):
        context = MagicMock()
        context.is_dirty = True
        context.original_branch = "sbs-ru"
        mock_context_class.return_value = context

        result = execute_sync(str(self.thread_dir))

        self.assertEqual(result, 1)
        context.restore_original_state.assert_not_called()

    @patch(
        "kamma.upstream_sync.scripts.execute_sync.get_run_specific_exclusions",
        return_value=[],
    )
    @patch(
        "kamma.upstream_sync.scripts.execute_sync.get_permanent_exclusions",
        return_value=[],
    )
    @patch("kamma.upstream_sync.scripts.execute_sync.verify_manifest", return_value=0)
    @patch("kamma.upstream_sync.scripts.execute_sync.load_accepted_sync_state")
    @patch("kamma.upstream_sync.scripts.execute_sync.run_git")
    @patch("kamma.upstream_sync.scripts.execute_sync.GitContext")
    def test_dry_run_allowed_on_dirty_working_tree(
        self,
        mock_context_class,
        mock_run_git,
        mock_load_state,
        mock_verify_manifest,
        mock_permanent,
        mock_run_specific,
    ):
        context = MagicMock()
        context.is_dirty = True
        context.original_branch = "sbs-ru"
        mock_context_class.return_value = context
        mock_load_state.return_value = _ACCEPTED_STATE
        mock_run_git.side_effect = [
            MagicMock(stdout=""),  # git fetch upstream
            MagicMock(stdout="newsha456\n"),  # rev-parse upstream/main
        ]

        result = execute_sync(str(self.thread_dir), dry_run=True)

        self.assertEqual(result, 0)
        mock_verify_manifest.assert_called_once()

    @patch("kamma.upstream_sync.scripts.execute_sync.verify_manifest", return_value=1)
    @patch("kamma.upstream_sync.scripts.execute_sync.load_accepted_sync_state")
    @patch("kamma.upstream_sync.scripts.execute_sync.run_git")
    @patch("kamma.upstream_sync.scripts.execute_sync.GitContext")
    def test_execute_sync_rejects_invalid_manifest(
        self,
        mock_context_class,
        mock_run_git,
        mock_load_state,
        mock_verify_manifest,
    ):
        context = MagicMock()
        context.is_dirty = False
        context.original_branch = "sbs-ru"
        mock_context_class.return_value = context
        mock_load_state.return_value = _ACCEPTED_STATE
        mock_run_git.side_effect = [
            MagicMock(stdout=""),  # git fetch upstream
            MagicMock(stdout="newsha456\n"),  # rev-parse upstream/main
        ]

        result = execute_sync(str(self.thread_dir))

        self.assertEqual(result, 1)
        mock_verify_manifest.assert_called_once_with(
            str(self.thread_dir),
            accepted_sync_state=_ACCEPTED_STATE,
            allow_discuss=False,
            allow_blockers=False,
        )
        mock_run_git.assert_any_call(["git", "fetch", "upstream"])

    @patch("kamma.upstream_sync.scripts.execute_sync.GitContext")
    def test_execute_sync_rejects_wrong_starting_branch(self, mock_context_class):
        context = MagicMock()
        context.is_dirty = False
        context.original_branch = "feature-work"
        mock_context_class.return_value = context

        result = execute_sync(str(self.thread_dir))

        self.assertEqual(result, 1)

    @patch("kamma.upstream_sync.scripts.execute_sync.subprocess.run")
    @patch("kamma.upstream_sync.scripts.execute_sync.load_registry")
    @patch(
        "kamma.upstream_sync.scripts.execute_sync.run_sync_assertions", return_value=0
    )
    @patch("kamma.upstream_sync.scripts.execute_sync.verify_manifest", return_value=0)
    @patch("kamma.upstream_sync.scripts.execute_sync.load_accepted_sync_state")
    @patch("kamma.upstream_sync.scripts.execute_sync.run_git")
    @patch("kamma.upstream_sync.scripts.execute_sync.Path.exists", return_value=False)
    @patch("kamma.upstream_sync.scripts.execute_sync.GitContext")
    def test_execute_sync_updates_as_upstream_ref_to_manifest_sha(
        self,
        mock_context_class,
        mock_path_exists,
        mock_run_git,
        mock_load_state,
        mock_verify_manifest,
        mock_run_assertions,
        mock_load_registry,
        mock_subprocess_run,
    ):
        context = MagicMock()
        context.is_dirty = False
        context.original_branch = "sbs-ru"
        mock_context_class.return_value = context
        mock_load_state.return_value = _ACCEPTED_STATE
        mock_load_registry.return_value = _REGISTRY_EMPTY

        mock_run_git.side_effect = [
            MagicMock(stdout=""),  # git fetch upstream
            MagicMock(stdout="newsha456\n"),  # rev-parse upstream/main
            MagicMock(stdout="localsha789\n"),  # rev-parse HEAD
            MagicMock(stdout=""),  # update-ref refs/heads/as_upstream newsha456
            MagicMock(stdout=""),  # checkout as_upstream -- .
        ]

        mock_subprocess_run.return_value = MagicMock(returncode=0)
        result = execute_sync(str(self.thread_dir))

        self.assertEqual(result, 0)
        mock_verify_manifest.assert_called_once_with(
            str(self.thread_dir),
            accepted_sync_state=_ACCEPTED_STATE,
            allow_discuss=False,
            allow_blockers=False,
        )
        mock_run_git.assert_any_call(
            ["git", "update-ref", "refs/heads/as_upstream", "newsha456"]
        )
        mock_run_assertions.assert_called_once_with("localsha789")
        self.assertNotIn(
            (["git", "reset", "--hard", "newsha456"],),
            [call.args for call in mock_run_git.call_args_list],
        )
        self.assertNotIn(
            (["git", "add", "."],),
            [call.args for call in mock_run_git.call_args_list],
        )

    @patch("kamma.upstream_sync.scripts.execute_sync.subprocess.run")
    @patch("kamma.upstream_sync.scripts.execute_sync.load_registry")
    @patch(
        "kamma.upstream_sync.scripts.execute_sync.run_sync_assertions", return_value=0
    )
    @patch("kamma.upstream_sync.scripts.execute_sync.verify_manifest", return_value=0)
    @patch("kamma.upstream_sync.scripts.execute_sync.load_accepted_sync_state")
    @patch("kamma.upstream_sync.scripts.execute_sync.run_git")
    @patch("kamma.upstream_sync.scripts.execute_sync.GitContext")
    def test_execute_sync_writes_done_marker_on_success(
        self,
        mock_context_class,
        mock_run_git,
        mock_load_state,
        mock_verify_manifest,
        mock_run_assertions,
        mock_load_registry,
        mock_subprocess_run,
    ):
        context = MagicMock()
        context.is_dirty = False
        context.original_branch = "sbs-ru"
        mock_context_class.return_value = context
        mock_load_state.return_value = _ACCEPTED_STATE
        mock_load_registry.return_value = _REGISTRY_EMPTY
        mock_run_git.side_effect = [
            MagicMock(stdout=""),  # git fetch upstream
            MagicMock(stdout="newsha456\n"),  # rev-parse upstream/main
            MagicMock(stdout="localsha789\n"),  # rev-parse HEAD
            MagicMock(stdout=""),  # update-ref refs/heads/as_upstream newsha456
            MagicMock(stdout=""),  # restore --source as_upstream --worktree -- .
        ]
        mock_subprocess_run.return_value = MagicMock(returncode=0)

        result = execute_sync(str(self.thread_dir))

        self.assertEqual(result, 0)
        marker_path = self.thread_dir / "execute_sync_done.json"
        self.assertTrue(marker_path.exists())
        marker = json.loads(marker_path.read_text(encoding="utf-8"))
        self.assertEqual(marker["to_upstream_sha"], "newsha456")
        self.assertIn("executed_at", marker)

    @patch("kamma.upstream_sync.scripts.execute_sync.propagate_upstream_deletions")
    @patch("kamma.upstream_sync.scripts.execute_sync.subprocess.run")
    @patch("kamma.upstream_sync.scripts.execute_sync.load_registry")
    @patch(
        "kamma.upstream_sync.scripts.execute_sync.run_sync_assertions", return_value=0
    )
    @patch("kamma.upstream_sync.scripts.execute_sync.verify_manifest", return_value=0)
    @patch("kamma.upstream_sync.scripts.execute_sync.load_accepted_sync_state")
    @patch("kamma.upstream_sync.scripts.execute_sync.run_git")
    @patch("kamma.upstream_sync.scripts.execute_sync.GitContext")
    def test_pull_uses_analysed_sha_when_upstream_has_moved(
        self,
        mock_context_class,
        mock_run_git,
        mock_load_state,
        mock_verify_manifest,
        mock_run_assertions,
        mock_load_registry,
        mock_subprocess_run,
        mock_deletions,
    ):
        mock_context_class.return_value = MagicMock(
            is_dirty=False, original_branch="sbs-ru"
        )
        mock_load_state.return_value = _ACCEPTED_STATE
        mock_load_registry.return_value = _REGISTRY_EMPTY
        mock_subprocess_run.return_value = MagicMock(returncode=0)
        mock_run_git.side_effect = [
            MagicMock(stdout=""),  # git fetch upstream
            MagicMock(stdout="movedtip999\n"),  # rev-parse upstream/main
            MagicMock(stdout="localsha789\n"),  # rev-parse HEAD
            MagicMock(stdout=""),  # update-ref
            MagicMock(stdout=""),  # restore
        ]

        self.assertEqual(execute_sync(str(self.thread_dir)), 0)

        mock_run_git.assert_any_call(
            ["git", "update-ref", "refs/heads/as_upstream", "newsha456"]
        )
        self.assertEqual(mock_deletions.call_args.kwargs["target_sha"], "newsha456")
        done = json.loads(
            (self.thread_dir / "execute_sync_done.json").read_text(encoding="utf-8")
        )
        self.assertEqual(done["to_upstream_sha"], "newsha456")

    @patch("kamma.upstream_sync.scripts.execute_sync.subprocess.run")
    @patch("kamma.upstream_sync.scripts.execute_sync.load_registry")
    @patch(
        "kamma.upstream_sync.scripts.execute_sync.run_sync_assertions", return_value=0
    )
    @patch("kamma.upstream_sync.scripts.execute_sync.verify_manifest", return_value=0)
    @patch("kamma.upstream_sync.scripts.execute_sync.load_accepted_sync_state")
    @patch("kamma.upstream_sync.scripts.execute_sync.run_git")
    @patch("kamma.upstream_sync.scripts.execute_sync.Path.exists", return_value=False)
    @patch("kamma.upstream_sync.scripts.execute_sync.GitContext")
    def test_execute_sync_stages_only_when_stage_flag_is_set(
        self,
        mock_context_class,
        mock_path_exists,
        mock_run_git,
        mock_load_state,
        mock_verify_manifest,
        mock_run_assertions,
        mock_load_registry,
        mock_subprocess_run,
    ):
        context = MagicMock()
        context.is_dirty = False
        context.original_branch = "sbs-ru"
        mock_context_class.return_value = context
        mock_load_state.return_value = _ACCEPTED_STATE
        mock_load_registry.return_value = _REGISTRY_EMPTY
        mock_run_git.side_effect = [
            MagicMock(stdout=""),
            MagicMock(stdout="newsha456\n"),
            MagicMock(stdout="localsha789\n"),
            MagicMock(stdout=""),
            MagicMock(stdout=""),
            MagicMock(stdout=""),
        ]

        mock_subprocess_run.return_value = MagicMock(returncode=0)
        result = execute_sync(str(self.thread_dir), stage=True)

        self.assertEqual(result, 0)
        mock_run_git.assert_any_call(["git", "add", "."])
        mock_run_assertions.assert_called_once_with("localsha789")

    @patch("kamma.upstream_sync.scripts.execute_sync.subprocess.run")
    @patch("kamma.upstream_sync.scripts.execute_sync.Path.exists", return_value=False)
    @patch("kamma.upstream_sync.scripts.execute_sync.load_registry")
    @patch(
        "kamma.upstream_sync.scripts.execute_sync.run_sync_assertions", return_value=0
    )
    @patch("kamma.upstream_sync.scripts.execute_sync.verify_manifest", return_value=0)
    @patch("kamma.upstream_sync.scripts.execute_sync.load_accepted_sync_state")
    @patch("kamma.upstream_sync.scripts.execute_sync.run_git")
    @patch("kamma.upstream_sync.scripts.execute_sync.GitContext")
    def test_execute_sync_uses_path_separator_for_restore(
        self,
        mock_context_class,
        mock_run_git,
        mock_load_state,
        mock_verify_manifest,
        mock_run_assertions,
        mock_load_registry,
        mock_path_exists,
        mock_subprocess_run,
    ):
        context = MagicMock()
        context.is_dirty = False
        context.original_branch = "sbs-ru"
        mock_context_class.return_value = context
        mock_load_state.return_value = _ACCEPTED_STATE
        mock_load_registry.return_value = RegistryData(
            modified_upstream_files=[
                ModifiedUpstreamEntry(path="db/models.py", discuss=False),
            ],
            russian_copies={},
            sbs_copies={},
            dps_copies={},
            tamil_copies={},
            inspired_by_upstream={},
            unique_paths=[],
            no_sync_files=[],
            skip_sync_patterns=[],
        )
        mock_run_git.side_effect = [
            MagicMock(stdout=""),
            MagicMock(stdout="newsha456\n"),
            MagicMock(stdout="localsha789\n"),
            MagicMock(stdout=""),
            MagicMock(stdout=""),
            MagicMock(stdout=""),
        ]
        mock_subprocess_run.return_value = MagicMock(returncode=0)

        result = execute_sync(str(self.thread_dir))

        self.assertEqual(result, 0)
        mock_run_assertions.assert_called_once_with("localsha789")
        mock_run_git.assert_any_call(
            [
                "git",
                "restore",
                "--source",
                "localsha789",
                "--staged",
                "--worktree",
                "--",
                "db/models.py",
            ]
        )

    @patch("kamma.upstream_sync.scripts.execute_sync.subprocess.run")
    @patch("kamma.upstream_sync.scripts.execute_sync.load_registry")
    @patch(
        "kamma.upstream_sync.scripts.execute_sync.run_sync_assertions", return_value=1
    )
    @patch("kamma.upstream_sync.scripts.execute_sync.verify_manifest", return_value=0)
    @patch("kamma.upstream_sync.scripts.execute_sync.load_accepted_sync_state")
    @patch("kamma.upstream_sync.scripts.execute_sync.run_git")
    @patch("kamma.upstream_sync.scripts.execute_sync.GitContext")
    def test_execute_sync_fails_when_assertions_fail(
        self,
        mock_context_class,
        mock_run_git,
        mock_load_state,
        mock_verify_manifest,
        mock_run_assertions,
        mock_load_registry,
        mock_subprocess_run,
    ):
        context = MagicMock()
        context.is_dirty = False
        context.original_branch = "sbs-ru"
        mock_context_class.return_value = context
        mock_load_state.return_value = _ACCEPTED_STATE
        mock_load_registry.return_value = _REGISTRY_EMPTY
        mock_run_git.side_effect = [
            MagicMock(stdout=""),
            MagicMock(stdout="newsha456\n"),
            MagicMock(stdout="localsha789\n"),
            MagicMock(stdout=""),
            MagicMock(stdout=""),
        ]

        mock_subprocess_run.return_value = MagicMock(returncode=0)
        result = execute_sync(str(self.thread_dir))

        self.assertEqual(result, 1)
        mock_run_assertions.assert_called_once_with("localsha789")

    @patch("kamma.upstream_sync.scripts.execute_sync.subprocess.run")
    @patch("kamma.upstream_sync.scripts.execute_sync.load_registry")
    @patch(
        "kamma.upstream_sync.scripts.execute_sync.run_sync_assertions", return_value=0
    )
    @patch("kamma.upstream_sync.scripts.execute_sync.verify_manifest", return_value=0)
    @patch("kamma.upstream_sync.scripts.execute_sync.load_accepted_sync_state")
    @patch("kamma.upstream_sync.scripts.execute_sync.run_git")
    @patch("kamma.upstream_sync.scripts.execute_sync.Path.exists", return_value=False)
    @patch("kamma.upstream_sync.scripts.execute_sync.GitContext")
    def test_execute_sync_uses_restore_worktree_not_checkout(
        self,
        mock_context_class,
        mock_path_exists,
        mock_run_git,
        mock_load_state,
        mock_verify_manifest,
        mock_run_assertions,
        mock_load_registry,
        mock_subprocess_run,
    ):
        context = MagicMock()
        context.is_dirty = False
        context.original_branch = "sbs-ru"
        mock_context_class.return_value = context
        mock_load_state.return_value = _ACCEPTED_STATE
        mock_load_registry.return_value = _REGISTRY_EMPTY
        mock_run_git.side_effect = [
            MagicMock(stdout=""),  # git fetch upstream
            MagicMock(stdout="newsha456\n"),  # rev-parse upstream/main
            MagicMock(stdout="localsha789\n"),  # rev-parse HEAD
            MagicMock(stdout=""),  # update-ref
            MagicMock(stdout=""),  # restore/checkout
        ]

        mock_subprocess_run.return_value = MagicMock(returncode=0)
        result = execute_sync(str(self.thread_dir))

        self.assertEqual(result, 0)
        called_commands = [call.args[0] for call in mock_run_git.call_args_list]
        self.assertIn(
            [
                "git",
                "restore",
                "--overlay",
                "--source",
                "as_upstream",
                "--worktree",
                "--",
                ".",
            ],
            called_commands,
        )
        self.assertNotIn(
            ["git", "checkout", "as_upstream", "--", "."],
            called_commands,
        )

    @patch("kamma.upstream_sync.scripts.execute_sync.run_git")
    def test_run_sync_assertions_uses_python_git_checks(self, mock_run_git):
        mock_run_git.side_effect = [
            MagicMock(stdout="db/models.py | 2 +-\n"),
            MagicMock(stdout="db/models.py\nexporter/goldendict/templates/new.jinja\n"),
            MagicMock(stdout="exporter/goldendict/templates/new.jinja\n"),
        ]

        result = run_sync_assertions("oldsha123")

        self.assertEqual(result, 0)
        self.assertEqual(
            [call.args[0] for call in mock_run_git.call_args_list],
            [
                ["git", "diff", "--stat", "oldsha123"],
                ["git", "diff", "--name-only", "oldsha123"],
                ["git", "diff", "--name-only", "--diff-filter=A", "oldsha123"],
            ],
        )


class ResolveTargetShaTest(unittest.TestCase):
    """The pull targets the analysed manifest SHA, checked against a real history."""

    def _git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t.t", *args],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()

    def setUp(self) -> None:
        clean_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env_patcher = patch.dict(os.environ, clean_env, clear=True)
        env_patcher.start()
        self.addCleanup(env_patcher.stop)
        self.repo = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.repo, ignore_errors=True)
        self._git("init", "-q")
        self._git("commit", "-q", "--allow-empty", "-m", "analysed")
        self.analysed = self._git("rev-parse", "HEAD")
        self._git("commit", "-q", "--allow-empty", "-m", "newer")
        self.tip = self._git("rev-parse", "HEAD")

    def test_tip_equal_to_manifest_is_used(self) -> None:
        self.assertEqual(
            resolve_target_sha(self.tip, self.tip, repo_root=self.repo), self.tip
        )

    @patch("kamma.upstream_sync.scripts.execute_sync.pr")
    def test_upstream_ahead_keeps_manifest_sha_and_warns(self, mock_pr) -> None:
        self.assertEqual(
            resolve_target_sha(self.analysed, self.tip, repo_root=self.repo),
            self.analysed,
        )
        mock_pr.amber.assert_called_once()

    def test_manifest_sha_missing_from_upstream_history_is_rejected(self) -> None:
        self._git("checkout", "-q", "--orphan", "rewritten")
        self._git("commit", "-q", "--allow-empty", "-m", "rewritten history")
        rewritten_tip = self._git("rev-parse", "HEAD")
        self.assertIsNone(
            resolve_target_sha(self.analysed, rewritten_tip, repo_root=self.repo)
        )


class RealGitRestoreBehaviorTest(unittest.TestCase):
    """Empirically pin the git contract that execute_sync.py step 5 depends on.

    execute_sync.py:222 runs `git restore --source as_upstream --worktree -- .`.
    These tests run that exact command against a real throwaway repository and
    assert the two properties the sync relies on: (1) the index is left
    untouched so sync changes stay unstaged for review, and (2) files deleted
    upstream are removed from the worktree (an accepted behavior change from the
    old `git checkout as_upstream -- .`, which left them in place).
    """

    def _git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()

    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp()
        self.repo = Path(self.tmp)
        self._git("init", "-q")
        self._git("config", "user.email", "t@t.t")
        self._git("config", "user.name", "t")
        (self.repo / "a.txt").write_text("orig\n", encoding="utf-8")
        (self.repo / "b.txt").write_text("keep\n", encoding="utf-8")
        self._git("add", ".")
        self._git("commit", "-qm", "base")
        self.base_branch = self._git("rev-parse", "--abbrev-ref", "HEAD")
        self._git("checkout", "-q", "-b", "as_upstream")
        (self.repo / "a.txt").write_text("changed\n", encoding="utf-8")
        (self.repo / "c.txt").write_text("new\n", encoding="utf-8")
        self._git("rm", "-q", "b.txt")
        self._git("add", "-A")
        self._git("commit", "-qm", "upstream")
        self._git("checkout", "-q", self.base_branch)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_restore_worktree_leaves_index_unstaged_and_propagates_deletion(
        self,
    ) -> None:
        # Exact command from execute_sync.py step 5.
        self._git("restore", "--source", "as_upstream", "--worktree", "--", ".")

        # 1. Index untouched -> nothing staged.
        self.assertEqual(self._git("diff", "--cached", "--name-only"), "")
        # 2. Worktree-vs-index diff (unstaged) covers the modification and the
        #    deletion; both land in the worktree, neither in the index.
        unstaged = set(self._git("diff", "--name-only").splitlines())
        self.assertEqual(unstaged, {"a.txt", "b.txt"})
        self.assertEqual((self.repo / "a.txt").read_text(encoding="utf-8"), "changed\n")
        # 3. Upstream-deleted file removed from the worktree.
        self.assertFalse((self.repo / "b.txt").exists())
        # 4. Upstream-added file present but untracked (unstaged).
        self.assertTrue((self.repo / "c.txt").exists())
        self.assertEqual(self._git("ls-files", "c.txt"), "")

    def test_old_checkout_did_not_propagate_deletion(self) -> None:
        # Documents the contrast with the previous command, which left the
        # upstream-deleted file in place (the behavior the spec assumed but
        # which was changed deliberately).
        self._git("checkout", "as_upstream", "--", ".")
        self.assertTrue((self.repo / "b.txt").exists())


if __name__ == "__main__":
    unittest.main()
