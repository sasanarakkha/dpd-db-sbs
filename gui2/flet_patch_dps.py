"""Keep the Flet 1.0 connection alive when an answer comes for a removed control."""

from typing import Any

from flet.messaging.session import Session


def _handle_invoke_method_results(
    self: Session, control_id: int, call_id: str, result: Any, error: str | None
) -> None:
    """Give the answer to the waiting call, also when its control is gone.

    Flet 1.0 raises here for a removed control. That ends the receive loop, and the
    app no longer reacts to anything. It happens when a word is loaded or cleared
    before the client has answered a `focus()` on a field of the word before.
    """
    # both dicts are private to Session, so their names are mangled
    event = getattr(self, "_Session__method_calls").pop(call_id, None)
    if event is None:
        return
    getattr(self, "_Session__method_call_results")[event] = (result, error)
    event.set()


def apply_flet_patch() -> None:
    """Flet fixed this in 1.1.0: delete this file and its call when Flet is updated."""
    Session.handle_invoke_method_results = _handle_invoke_method_results
