"""Compile HTML data for SBS Help, Abbreviations, Thanks & Bibliography."""

from sqlalchemy.orm import Session

from exporter.goldendict.export_help_dps import build_help_entries_dps
from tools.goldendict_exporter import DictEntry
from tools.paths_dps import DPSPaths
from tools.printer import printer as pr
from tools.utils_sbs import RenderedSizes, default_rendered_sizes


def generate_help_html(
    __db_session__: Session,
    pth: DPSPaths,
    show_ru_data=False,
) -> tuple[list[DictEntry], RenderedSizes]:
    """generating html of all help files used in the dictionary"""
    pr.green_tmr("generating help html")

    size_dict = default_rendered_sizes()
    help_data_list, help_size = build_help_entries_dps(
        pth,
        "exporter/goldendict/sbs_templates",
        "help_abbrev_sbs.jinja",
        "help_help_sbs.jinja",
        russian=False,
        show_ru_data=show_ru_data,
    )
    size_dict["help"] += help_size

    pr.yes(len(help_data_list))
    return help_data_list, size_dict
