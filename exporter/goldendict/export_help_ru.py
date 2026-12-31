"""Compile HTML data for Russian Help, Abbreviations, Thanks & Bibliography."""

from sqlalchemy.orm import Session

from exporter.goldendict.export_help_dps import build_help_entries_dps
from tools.goldendict_exporter import DictEntry
from tools.paths import ProjectPaths
from tools.paths_ru import RuPaths
from tools.printer import printer as pr
from tools.utils import RenderedSizes, default_rendered_sizes


def generate_help_html(
    __db_session__: Session,
    pth: ProjectPaths,
    rupth: RuPaths,
    show_ru_data=False,
) -> tuple[list[DictEntry], RenderedSizes]:
    """generating html of all help files used in the dictionary"""
    pr.green_tmr("generating help html")

    size_dict = default_rendered_sizes()
    help_data_list, help_size = build_help_entries_dps(
        rupth,
        "exporter/goldendict/ru_components/templates",
        "help_abbrev_ru.jinja",
        "help_help_ru.jinja",
        russian=True,
        show_ru_data=show_ru_data,
    )
    size_dict["help"] += help_size

    pr.yes(len(help_data_list))
    return help_data_list, size_dict
