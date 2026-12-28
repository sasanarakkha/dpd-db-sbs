"""Shared pytest setup: keep colour codes out of the output which tests compare."""

import os

# Rich adds colour codes when FORCE_COLOR has any value, even "0".
os.environ.pop("FORCE_COLOR", None)
