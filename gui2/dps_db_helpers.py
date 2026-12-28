from sqlalchemy.orm.session import Session
from db.models import Russian, SBS
from tools.example_cleaning import remove_bold_tags


def fetch_ru(db_session: Session, headword_id: int) -> Russian | None:
    """Fetch Russian word from db."""
    return db_session.query(Russian).filter(Russian.id == headword_id).first()


def fetch_sbs(db_session: Session, headword_id: int) -> SBS | None:
    """Fetch SBS word from db."""
    return db_session.query(SBS).filter(SBS.id == headword_id).first()


def other_class_translation_rows(
    db_session: Session, headword_id: int, form_values: dict[str, str | None]
) -> list[SBS]:
    """The other words whose class translation a save of this form changes too: they
    have the same sentence and the translation this word had before. The bold tags
    do not count, because every word marks itself in the sentence."""
    new_translation = form_values.get("dps_class_example_translation")
    sentence = remove_bold_tags(form_values.get("dps_class_example") or "").strip()
    if not new_translation or not sentence:
        return []

    with db_session.no_autoflush:
        saved = fetch_sbs(db_session, headword_id)
        old_translation = saved.class_example_translation if saved else ""
        if not old_translation or old_translation == new_translation:
            return []

        rows = (
            db_session.query(SBS)
            .filter(
                SBS.class_example_translation == old_translation, SBS.id != headword_id
            )
            .all()
        )
    return [
        row for row in rows if remove_bold_tags(row.class_example).strip() == sentence
    ]
