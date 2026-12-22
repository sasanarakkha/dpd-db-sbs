"""Compare the Russian Sutta Central JSON of the pre-port exporter with the current one, byte for byte.

Reads dpd.db through a read-only connection and writes only to a temporary folder.
"""

import importlib.util
import sqlite3
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from types import ModuleType
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import db.db_helpers
import tools.paths_ru
from tools.printer import printer as pr

REPO = Path(__file__).resolve().parents[4]
REL = "exporter/sutta_central/sutta_central_exporter_ru.py"
OLD_COMMIT = "9ee551261"
NEW_FILE = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / REL
MODES: list[tuple[bool, bool]] = [(False, False), (True, False), (True, True)]


def read_only_session(_db_path: Path) -> Session:
    uri = f"file:{REPO / 'dpd.db'}?mode=ro"
    engine = create_engine("sqlite://", creator=lambda: sqlite3.connect(uri, uri=True))
    return Session(bind=engine)


def load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def outputs(module: ModuleType, json_path: Path) -> list[bytes]:
    """The saved JSON for each option set; the first comes from a full run."""
    results: list[bytes] = []
    exporter: Any = module.SuttaCentralExporterRu()
    if exporter.ru_pth.sc_pli2ru_dpd_json != json_path:
        raise RuntimeError("the exporter is not writing to the temporary folder")
    for with_ai, with_eng_fallback in MODES:
        if results:
            exporter.with_ai = with_ai
            exporter.with_eng_fallback = with_eng_fallback
            exporter.sc_dict.clear()
            exporter.sc_dict_compiled.clear()
            exporter.no_entries_list.clear()
            exporter.make_sc_dict()
            exporter.compile_sc_dict()
            exporter.save_sc_dict()
        results.append(json_path.read_bytes())
    return results


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        json_path = Path(folder) / "out" / "pli2ru_dpd.json"

        class TemporaryRuPaths(tools.paths_ru.RuPaths):
            def __init__(self) -> None:
                super().__init__()
                self.sc_pli2ru_dpd_json = json_path

        # both exporters import these two names, so patch them before loading
        setattr(db.db_helpers, "get_db_session", read_only_session)
        setattr(tools.paths_ru, "RuPaths", TemporaryRuPaths)

        old_file = Path(folder) / "old_exporter.py"
        old_file.write_bytes(
            subprocess.check_output(["git", "show", f"{OLD_COMMIT}:{REL}"], cwd=REPO)
        )
        old = outputs(load_module("old_exporter", old_file), json_path)
        new = outputs(load_module("new_exporter", NEW_FILE), json_path)

    failed = False
    for mode, before, after in zip(MODES, old, new, strict=True):
        same = before == after and len(before) > 1000
        failed = failed or not same
        line = f"with_ai, with_eng_fallback = {mode}: {len(before)} and {len(after)} bytes, sha256 {sha256(after).hexdigest()[:12]}"
        if same:
            pr.green(f"{line}: identical")
        else:
            pr.red(f"{line}: DIFFERENT")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
