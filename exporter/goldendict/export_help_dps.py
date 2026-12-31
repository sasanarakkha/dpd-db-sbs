"""Build the RU and SBS help entries, taking the rest of the help from upstream's `export_help.py`."""

from dataclasses import dataclass
from typing import cast

from jinja2 import Environment, FileSystemLoader
from minify_html import minify

from exporter.goldendict.data_classes_dps import AbbreviationsData, HelpData
from exporter.goldendict.export_help import (
    Abbreviation,
    Help,
    add_abbrev_other_html,
    add_bibliography,
    add_citation,
    add_thanks,
)
from exporter.jinja2_env import get_jinja2_env
from tools.goldendict_exporter import DictEntry
from tools.paths import ProjectPaths
from tools.paths_dps import DPSPaths
from tools.paths_ru import RuPaths
from tools.tsv_read_write import read_tsv_dict
from tools.utils import squash_whitespaces


@dataclass
class AbbreviationDps(Abbreviation):
    """abbreviations.tsv columns with the Russian ones"""

    ru_abbrev: str
    ru_meaning: str


@dataclass
class HelpDps(Help):
    """help.tsv columns with the Russian ones"""

    ru_help: str
    ru_meaning: str


def build_help_entries_dps(
    paths: RuPaths | DPSPaths,
    templates_dir: str,
    abbrev_template: str,
    help_template: str,
    russian: bool,
    show_ru_data: bool,
) -> tuple[list[DictEntry], int]:
    """Return all help entries and their size.

    `russian` selects the Russian headwords. Templates missing in
    `templates_dir` are taken from upstream's folder.
    """
    jinja_env = get_jinja2_env(templates_dir)
    jinja_env.loader = FileSystemLoader(
        [templates_dir, "exporter/goldendict/templates"]
    )
    # upstream's functions read only the TSV paths, which both classes have
    pth = cast(ProjectPaths, paths)

    # a plain header for bibliography, thanks and citation
    header = HelpData(None, jinja_env).header

    groups = [
        add_abbrev_html_dps(pth, jinja_env, abbrev_template, russian, show_ru_data),
        add_help_html_dps(pth, jinja_env, help_template, russian, show_ru_data),
        add_bibliography(pth, header),
        add_thanks(pth, header),
        add_citation(header),
        add_abbrev_other_html(pth, jinja_env),
    ]

    entries = [entry for group in groups for entry in group]
    help_size = sum(len(str(group)) for group in groups)
    return entries, help_size


def add_abbrev_html_dps(
    pth: ProjectPaths,
    jinja_env: Environment,
    template_name: str,
    russian: bool,
    show_ru_data: bool,
) -> list[DictEntry]:
    help_data_list: list[DictEntry] = []

    items = [
        AbbreviationDps(
            abbrev=x["abbrev"],
            meaning=x["meaning"],
            pali=x["pāli"],
            example=x["example"],
            information=x["explanation"],
            ru_abbrev=x["ru_abbrev"],
            ru_meaning=x["ru_meaning"],
        )
        for x in read_tsv_dict(pth.abbreviations_tsv_path)
    ]
    template = jinja_env.get_template(template_name)

    # The secondary header has no per-entry variables — render it once.
    header_squashed = squash_whitespaces(AbbreviationsData(None, jinja_env).header)

    for i in items:
        content = template.render(i=i, show_ru_data=show_ru_data)
        final_html = header_squashed + minify(f"<body>{content}</body></html>")
        word = i.ru_abbrev if russian and i.ru_abbrev else i.abbrev

        help_data_list.append(
            DictEntry(
                word=word,
                definition_html=final_html,
                definition_plain="",
                synonyms=[],
            )
        )

    return help_data_list


def add_help_html_dps(
    pth: ProjectPaths,
    jinja_env: Environment,
    template_name: str,
    russian: bool,
    show_ru_data: bool,
) -> list[DictEntry]:
    help_data_list: list[DictEntry] = []

    items = [
        HelpDps(
            help=x["help"],
            meaning=x["meaning"],
            ru_help=x["ru_help"],
            ru_meaning=x["ru_meaning"],
        )
        for x in read_tsv_dict(pth.help_tsv_path)
    ]
    template = jinja_env.get_template(template_name)

    # The secondary header has no per-entry variables — render it once.
    header_squashed = squash_whitespaces(HelpData(None, jinja_env).header)

    for i in items:
        content = template.render(i=i, show_ru_data=show_ru_data)
        final_html = header_squashed + minify(f"<body>{content}</body></html>")

        help_data_list.append(
            DictEntry(
                word=i.ru_help if russian else i.help,
                definition_html=final_html,
                definition_plain="",
                synonyms=[],
            )
        )

    return help_data_list
