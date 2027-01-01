"""Tests for download_pali_classes.sh: its download loop, run against a small local web server.

The script itself is never started: only the part from the loop to the end runs, in a temporary
folder and with local addresses instead of the real links.
"""

import os
import subprocess
import threading
from collections.abc import Iterator
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "scripts" / "bash" / "download_pali_classes.sh"
LOOP_START = "# Loop through the list of links and download them"


@pytest.fixture
def server(tmp_path: Path) -> Iterator[str]:
    """Serve one good file from a local address."""
    folder = tmp_path / "server"
    folder.mkdir()
    (folder / "good.zip").write_bytes(b"new content")
    handler = partial(SimpleHTTPRequestHandler, directory=str(folder))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as httpd:
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        yield f"http://127.0.0.1:{httpd.server_port}"
        httpd.shutdown()


def stand_ins(tmp_path: Path, **scripts: str) -> dict[str, str]:
    """A temporary HOME, and harmless commands that come first in the PATH.

    `uv` only prints what it is asked to print, so nothing of the real home folder is used.
    """
    home = tmp_path / "home"
    (home / "Downloads").mkdir(parents=True, exist_ok=True)
    commands = tmp_path / "bin"
    commands.mkdir(exist_ok=True)
    for name, body in {"uv": 'echo "$@" >&2', **scripts}.items():
        command = commands / name
        command.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        command.chmod(0o755)
    path = f"{commands}{os.pathsep}{os.environ['PATH']}"
    return {**os.environ, "HOME": str(home), "PATH": path, "no_proxy": "127.0.0.1"}


def run_loop(links: list[str], folder: Path) -> subprocess.CompletedProcess[str]:
    """Run the end of the script, from the loop on, in `folder` with `links`."""
    folder.mkdir()
    script = SCRIPT.read_text(encoding="utf-8")
    loop = script[script.index(LOOP_START) :]
    quoted = " ".join(f'"{link}"' for link in links)
    head = f'ASK_PY="{REPO_ROOT / "tools" / "ask.py"}"\nClass_links=({quoted})\n'
    (folder / "good.zip").write_bytes(b"old content")
    (folder / "missing.zip").write_bytes(b"old content")
    return subprocess.run(
        ["bash", "-c", head + loop],
        cwd=folder,
        env=stand_ins(folder.parent),
        capture_output=True,
        text=True,
        check=False,
    )


def test_download_folder_cannot_be_opened(tmp_path: Path) -> None:
    """Nothing is loaded. Before, the files went into the folder it was started in."""
    calls = tmp_path / "curl_calls"
    env = stand_ins(tmp_path, ping="exit 0", curl=f'pwd >> "{calls}"')
    (tmp_path / "home" / "Downloads" / "Pali_classes").write_text("a file")
    result = subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert not calls.exists()
    assert "All files downloaded successfully." not in result.stderr


def test_the_five_class_files_are_listed() -> None:
    script = SCRIPT.read_text(encoding="utf-8")
    assert script.count("dpd-pali-courses/releases/latest/download/") == 5


def test_good_link_replaces_the_old_file(server: str, tmp_path: Path) -> None:
    folder = tmp_path / "downloads"
    result = run_loop([f"{server}/good.zip"], folder)
    assert result.returncode == 0
    assert (folder / "good.zip").read_bytes() == b"new content"
    assert "All files downloaded successfully." in result.stderr


def test_missing_file_on_the_server(server: str, tmp_path: Path) -> None:
    """The old file stays, the other files still come, and the script reports the failure.

    Before, the error page replaced the old file and the script reported success.
    """
    folder = tmp_path / "downloads"
    result = run_loop([f"{server}/missing.zip", f"{server}/good.zip"], folder)
    assert result.returncode == 1
    assert (folder / "missing.zip").read_bytes() == b"old content"
    assert (folder / "good.zip").read_bytes() == b"new content"
    assert f"could not download {server}/missing.zip" in result.stderr
    assert "All files downloaded successfully." not in result.stderr
