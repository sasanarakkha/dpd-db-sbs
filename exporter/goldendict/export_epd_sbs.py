"""Compile HTML data for English to Pāḷi dictionary."""

from collections.abc import Iterable

from jinja2 import Environment
from minify_html import minify
from sqlalchemy.orm import Session

from db.models import Lookup
from tools.goldendict_exporter import DictEntry
from tools.paths_dps import DPSPaths
from tools.printer import printer as pr
from tools.utils import (
    RenderedSizes,
    default_rendered_sizes,
    extract_body,
    squash_whitespaces,
)
from exporter.jinja2_env import get_jinja2_env
from exporter.goldendict.data_classes_dps import EpdData


class EpdDataSBS(EpdData):
    """One word with its English, Russian and Tamil lines."""

    def __init__(
        self, lookup_key: str, html_entries: list[str], jinja_env: Environment
    ) -> None:
        self.lookup_key = lookup_key
        self.html_string = "<br>".join(html_entries)
        self.jinja_env = jinja_env
        self.header = self._generate_header()


def _add_entries(
    epd_dict: dict[str, list[str]], word: str, entries: Iterable[Iterable[str]]
) -> None:
    """Add one line of HTML for each entry to the lines that the word already has."""
    epd_dict.setdefault(word, []).extend(
        f"<b class='epd'>{lemma_clean}</b> {pos}. {meaning_plus_case}"
        for lemma_clean, pos, meaning_plus_case in entries
    )


def generate_epd_html(
    db_session: Session,
    pth: DPSPaths,
    show_ru_data: bool = False,
    show_ta_data: bool = False,
) -> tuple[list[DictEntry], RenderedSizes]:
    """generate html for english to pali dictionary using lookup table data"""

    size_dict = default_rendered_sizes()

    pr.green_tmr("generating epd html from lookup")

    jinja_env = get_jinja2_env("exporter/goldendict/sbs_templates")
    template = jinja_env.get_template("epd_sbs.jinja")

    # The keys keep the order of the database: English, then Russian, then Tamil.
    epd_dict: dict[str, list[str]] = {}
    for lookup_entry in db_session.query(Lookup).filter(Lookup.epd != "").all():
        _add_entries(epd_dict, lookup_entry.lookup_key, lookup_entry.epd_unpack)

    if show_ru_data:
        for lookup_entry in db_session.query(Lookup).filter(Lookup.rpd != "").all():
            _add_entries(epd_dict, lookup_entry.lookup_key, lookup_entry.rpd_unpack)

    if show_ta_data:
        for lookup_entry in db_session.query(Lookup).filter(Lookup.tpd != "").all():
            _add_entries(epd_dict, lookup_entry.lookup_key, lookup_entry.tpd_unpack)

    epd_data_list: list[DictEntry] = []

    if not epd_dict:
        pr.yes(0)
        return epd_data_list, size_dict

    # The header has no per-entry variables, so it is identical for every
    # entry — generate it once instead of per row.
    first_word, first_html_entries = next(iter(epd_dict.items()))
    header = EpdDataSBS(first_word, first_html_entries, jinja_env).header
    header_squashed = squash_whitespaces(header)

    for word, html_entries in epd_dict.items():
        html_rendered = template.render(
            d={"header": header, "html_string": "<br>".join(html_entries)}
        )

        # Re-calculate parts for parity
        body = extract_body(html_rendered)

        final_html = header_squashed + minify(body)

        size_dict["epd"] += len(final_html)
        size_dict["epd_header"] += len(header_squashed)

        res = DictEntry(
            word=word,
            definition_html=final_html,
            definition_plain="",
            synonyms=[],
        )

        epd_data_list.append(res)

    pr.yes(len(epd_data_list))
    return epd_data_list, size_dict
