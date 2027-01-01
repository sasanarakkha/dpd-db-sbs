"""SBS webapp templates hold only real differences and fall back to upstream's."""

import re
from pathlib import Path

from tools.paths import ProjectPaths
from tools.paths_ru import RuPaths

ROOT = Path(__file__).resolve().parent.parent
PTH = ProjectPaths(base_dir=ROOT, create_dirs=False)
RUPTH = RuPaths(base_dir=ROOT, create_dirs=False)
UPSTREAM_DIR = PTH.webapp_templates_dir
SBS_DIR = RUPTH.webapp_sbs_templates_dir


def test_no_sbs_template_is_a_copy_of_upstream() -> None:
    copies = sorted(
        sbs.name
        for sbs in SBS_DIR.glob("*.html")
        if (UPSTREAM_DIR / sbs.name).is_file()
        and sbs.read_bytes().split() == (UPSTREAM_DIR / sbs.name).read_bytes().split()
    )

    assert copies == [], f"delete these, upstream's file is used: {copies}"


def test_sbs_pages_search_both_template_folders() -> None:
    # read as text: importing the app needs the database
    main_ru = (ROOT / "exporter/webapp/main_ru.py").read_text(encoding="utf-8")
    call = re.search(
        r"^templates_sbs = Jinja2Templates\((.*?)\n?\)$",
        main_ru,
        re.DOTALL | re.MULTILINE,
    )

    assert call, "templates_sbs is no longer built with Jinja2Templates(...)"
    assert re.findall(r"webapp_\w*templates_dir", call[1]) == [
        "webapp_sbs_templates_dir",
        "webapp_templates_dir",
    ]


def _names_used_by_sbs_routes() -> set[str]:
    # read as text: importing the app needs the database
    main_ru = (ROOT / "exporter/webapp/main_ru.py").read_text(encoding="utf-8")
    toolkit = (ROOT / "exporter/webapp/toolkit.py").read_text(encoding="utf-8")
    literals = set(re.findall(r'"(\w+\.html)"', main_ru))
    constants = re.findall(r"pth\.(template_\w+)", toolkit)
    assert literals and constants, "the patterns no longer match the source"
    return literals | {getattr(PTH, name) for name in constants}


def test_every_sbs_template_name_is_found() -> None:
    ru_constants = {
        value
        for name, value in vars(RUPTH).items()
        if name.startswith("template_") and (UPSTREAM_DIR / str(value)).is_file()
    }

    missing = sorted(
        name
        for name in ru_constants | _names_used_by_sbs_routes()
        if not any((folder / name).is_file() for folder in (SBS_DIR, UPSTREAM_DIR))
    )

    assert missing == []


def test_sbs_pages_get_the_json_ld_upstream_home_needs() -> None:
    # read as text: importing the app needs the database
    main_ru = (ROOT / "exporter/webapp/main_ru.py").read_text(encoding="utf-8")

    assert re.search(
        r'^templates_sbs\.env\.globals\.update\([^)]*"site_json_ld": JSON_LD',
        main_ru,
        re.MULTILINE,
    ), "upstream's home.html cannot render without site_json_ld"
