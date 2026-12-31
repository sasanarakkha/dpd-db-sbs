"""Tests for the local patch of the Flet session."""

import asyncio
import importlib.metadata
import weakref

import pytest
from flet.messaging.session import Session

from gui2.flet_patch_dps import apply_flet_patch


def _session(monkeypatch: pytest.MonkeyPatch) -> Session:
    """A session that sends nothing and has no control on its page."""
    # setattr first, so that the patch is undone after the test
    monkeypatch.setattr(
        Session, "handle_invoke_method_results", Session.handle_invoke_method_results
    )
    apply_flet_patch()
    session = object.__new__(Session)
    setattr(session, "_Session__index", weakref.WeakValueDictionary())
    setattr(session, "_Session__method_calls", {})
    setattr(session, "_Session__method_call_results", {})
    setattr(session, "_Session__send_message", lambda _message: None)
    return session


def _answer(session: Session, error: str | None) -> object:
    """Ask a control something, and let the answer come after it was removed."""

    async def run() -> object:
        call = asyncio.create_task(session.invoke_method(7, "focus", None, timeout=1))
        await asyncio.sleep(0)
        (call_id,) = getattr(session, "_Session__method_calls")
        session.handle_invoke_method_results(7, call_id, "done", error)
        return await call

    return asyncio.run(run())


def test_the_answer_for_a_removed_control_reaches_its_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert _answer(_session(monkeypatch), None) == "done"


def test_an_error_for_a_removed_control_reaches_only_its_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(RuntimeError, match="no such field"):
        _answer(_session(monkeypatch), "no such field")


def test_an_answer_nobody_waits_for_is_dropped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _session(monkeypatch).handle_invoke_method_results(7, "unknown", None, None)


def test_the_patch_is_still_needed() -> None:
    """Fails after an update of Flet: 1.1.0 has the fix, so delete the patch."""
    major, minor = importlib.metadata.version("flet").split(".")[:2]
    assert (int(major), int(minor)) < (1, 1)
