# -*- coding: utf-8 -*-
"""Preview a word of the DPS tab as the SBS webapp page shows it, before it is saved.

The flow is upstream's `gui2/preview.py`, with the SBS template and the Russian
and SBS values of the form. Everything is rendered from transient copies: nothing
is added to a session and nothing is committed."""

from collections.abc import Awaitable, Callable

import flet as ft
from jinja2 import Environment, FileSystemLoader
from sqlalchemy.orm import Session

from db.models import (
    SBS,
    DpdHeadword,
    DpdRoot,
    FamilyRoot,
    FamilyWord,
    Russian,
    SuttaInfo,
    _load_sutta_alias_map,
)
from exporter.webapp.data_classes import HeadwordData
from gui2.dps_db_helpers import (
    fetch_ru,
    fetch_sbs,
    other_class_translation_rows,
)
from gui2.dps_fields_lists import RU_PREFIXES, SBS_PREFIXES
from gui2.preview import (
    _audio_script,
    _copy_of,
    _family_lists,
    _inflection_table,
    _WordWithRelations,
    open_preview,
    show_preview_dialog,
    write_preview,
)
from tools.configger import config_test
from tools.paths_ru import RuPaths

# The file name of the page, apart from the one Pass2Add writes for the user
PREVIEW_NAME = "dps"


def _with_form_values[T: (Russian, SBS)](
    model: type[T],
    word_id: int,
    saved: T | None,
    form_values: dict[str, str | None],
    prefixes: tuple[str, ...],
) -> T:
    """A transient row: the saved columns, overlaid with the form's fields as
    DpsView._update_russian_table and _update_sbs_table would write them."""
    columns = {column.name for column in model.__table__.columns} - {"id"}
    values = {name: getattr(saved, name) if saved else "" for name in columns}
    for field_name, value in form_values.items():
        name = field_name.removeprefix("dps_")
        if name in columns and name.startswith(prefixes):
            values[name] = value or ""
    return model(id=word_id, **values)


def render_dps_preview(
    db_session: Session, word_id: int, form_values: dict[str, str | None]
) -> str:
    """The SBS webapp headword HTML with the form's unsaved values, wrapped in a
    page with the webapp's css and js inlined."""
    rupth = RuPaths()

    with db_session.no_autoflush:
        word = db_session.get(DpdHeadword, word_id)
        if word is None:
            raise ValueError(f"no headword with id {word_id}")
        # a commit in any tab expires the row, and _copy_of takes only loaded columns
        for column in DpdHeadword.__table__.columns:
            getattr(word, column.name)
        copy = _copy_of(word)
        copy.ru = _with_form_values(
            Russian, word_id, fetch_ru(db_session, word_id), form_values, RU_PREFIXES
        )
        copy.sbs = _with_form_values(
            SBS, word_id, fetch_sbs(db_session, word_id), form_values, SBS_PREFIXES
        )

        rt = db_session.get(DpdRoot, copy.root_key) if copy.root_key else None
        fr = (
            db_session.query(FamilyRoot)
            .filter(
                FamilyRoot.root_key == copy.root_key,
                FamilyRoot.root_family == copy.family_root,
            )
            .first()
            if copy.root_key and copy.family_root
            else None
        )
        fw = db_session.get(FamilyWord, copy.family_word) if copy.family_word else None
        canonical = _load_sutta_alias_map().get(copy.lemma_1)
        su = db_session.get(SuttaInfo, canonical) if canonical else None
        fc, fi, fs = _family_lists(db_session, copy)
        if copy.pattern:
            copy.inflections_html = _inflection_table(db_session, copy)

    d = HeadwordData(_WordWithRelations(copy, rt, fr, fw, su), fc, fi, fs)  # type: ignore[arg-type]

    env = Environment(
        loader=FileSystemLoader(str(rupth.webapp_sbs_templates_dir)), autoescape=True
    )
    body = env.get_template(rupth.template_dpd_headword).render(
        d=d, show_tbw=config_test("dictionary", "show_tbw", "yes")
    )

    # the page wrapper is the one of gui2/preview.py::render_preview
    css = "".join(
        (rupth.webapp_static_dir / name).read_text(encoding="utf-8")
        for name in ("dpd.css", "home.css", "switch.css", "tt.css")
    )
    js = (rupth.webapp_static_dir / "dpd.js").read_text(encoding="utf-8")
    audio_script = _audio_script(copy)
    return (
        '<!DOCTYPE html><html lang="en" class="dark-mode"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Preview</title>"
        f"<style>{css}"
        f"{'' if audio_script else '.dpd-button.play{display:none}'}"
        "body{height:auto;overflow:auto;display:block;"
        "max-width:700px;margin:0 auto;padding:1em}</style>"
        f"<script>{js}</script>{audio_script}</head><body>{body}"
        "<script>document.querySelector('a[name=\"grammar-button\"]')?.click()</script>"
        "</body></html>"
    )


async def dps_preview_and_confirm(
    page: ft.Page,
    db_session: Session,
    word_id: int,
    form_values: dict[str, str | None],
    on_save: Callable[[], Awaitable[None]],
    on_cancel: Callable[[], None],
) -> None:
    """Open the preview in the browser, then ask: Save or Cancel."""
    url: str | None = None
    note = ""
    try:
        html = render_dps_preview(db_session, word_id, form_values)
        url = await open_preview(page, write_preview(html, PREVIEW_NAME))
    except Exception as ex:  # noqa: BLE001
        # as upstream: a broken preview must never block saving the word
        note = f"Preview failed: {ex!s}"

    others = len(other_class_translation_rows(db_session, word_id, form_values))
    if others:
        note = (
            f"{note or 'The preview opened in your browser.'}\n\n"
            "Save also changes the class translation of other words. "
            f"Other words with the same sentence: {others}"
        )
    await show_preview_dialog(page, url, on_save, on_cancel, note)
