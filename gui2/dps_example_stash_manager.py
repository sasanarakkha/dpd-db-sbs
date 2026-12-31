import json
import re
from contextlib import suppress
from pathlib import Path

from gui2.paths import Gui2Paths
from tools.printer import printer as pr

# The fields that Pass2Add's stash has too
SHARED_FIELDS = ("source", "sutta", "example")


class DpsExampleStashManager:
    """Manages stashing and reloading example data (source, sutta, example) for DPS fields."""

    def __init__(self, toolkit=None, stash_path: Path | None = None):
        self._toolkit = toolkit
        self._stash_path: Path = stash_path or Gui2Paths().example_stash_json_path
        self.stash_data: dict[str, dict[str, str]] = {}
        self._load()

    def _load(self) -> None:
        """Load stash data from JSON file."""
        if not self._stash_path.exists():
            self.stash_data = {}
            return

        try:
            with open(self._stash_path, "r", encoding="utf-8") as f:
                if loaded := json.load(f):
                    self.stash_data = loaded if isinstance(loaded, dict) else {}
        except (json.JSONDecodeError, OSError) as e:
            pr.red(f"Error loading DPS stash {self._stash_path}: {e}")
            self.stash_data = {}

    def _save(self) -> None:
        """Save current stash data to JSON file. A failed write keeps the old file."""
        temp_path = self._stash_path.with_name(f"{self._stash_path.name}.tmp")
        text = json.dumps(self.stash_data, indent=4, ensure_ascii=False)
        try:
            self._stash_path.parent.mkdir(parents=True, exist_ok=True)
            temp_path.write_text(text, encoding="utf-8")
            temp_path.replace(self._stash_path)
        except OSError as e:
            with suppress(OSError):
                temp_path.unlink()
            pr.red(f"Error saving DPS stash {self._stash_path}: {e}")

    def stash(self, key: str, fields_dict: dict[str, str]) -> None:
        """Stash data into specified slot."""
        # Clean example field if present
        if "example" in fields_dict:
            fields_dict["example"] = re.sub(r"</?b>", "", fields_dict["example"])

        self.stash_data[key] = fields_dict
        self._save()

    def reload(self, key: str) -> dict[str, str] | None:
        """Reload stashed data from specified slot."""
        self._load()
        return self.stash_data.get(key)

    @property
    def last_example(self) -> dict[str, str] | None:
        """Get the last stashed example."""
        return self.reload("last")

    @last_example.setter
    def last_example(self, value: dict[str, str]) -> None:
        """Set the last example."""
        self.stash("last", value)

    def stash_shared_example(self, fields_dict: dict[str, str]) -> None:
        """Stashes the shared example data for DPS fields, and its source, sutta and
        example for Pass2Add too."""
        self.stash("stash", fields_dict)
        if self._toolkit:
            self._toolkit.example_stash_manager.stash_shared_example(
                *(fields_dict.get(name, "") for name in SHARED_FIELDS)
            )

    def reload_shared_example(self) -> dict[str, str] | None:
        """Reloads the example stashed last, here or in Pass2Add. One stashed here
        also has its DPS-only fields (chant, translation)."""
        own = self.reload("stash")
        if not self._toolkit:
            return own
        shared = self._toolkit.example_stash_manager.reload_shared_example()
        if not shared:
            return own
        if own and shared == tuple(own.get(name, "") for name in SHARED_FIELDS):
            return own
        return dict(zip(SHARED_FIELDS, shared, strict=True))
