"""All file paths that get used in the dps related codes."""

import os
from pathlib import Path


class DPSPaths:
    def __init__(self, base_dir: Path | None = None, create_dirs: bool = True) -> None:
        if base_dir is None:
            # The current working directory of the shell.
            base_dir = Path(os.path.abspath("."))

        # exporter/sbs_templates
        self.templates_dir = base_dir / "exporter/goldendict/sbs_templates"

        # shared_data/reference_ru/
        self.abbreviations_tsv_path = (
            base_dir / "shared_data/reference_ru/abbreviations.tsv"
        )
        self.abbreviations_other_tsv_path = (
            base_dir / "shared_data/reference_ru/abbreviations_other.tsv"
        )
        self.bibliography_tsv_path = (
            base_dir / "shared_data/reference_ru/bibliography.tsv"
        )
        self.help_tsv_path = base_dir / "shared_data/reference_ru/help.tsv"
        self.thanks_tsv_path = base_dir / "shared_data/reference_ru/thanks.tsv"

        # shared_data
        self.sbs_index_path = base_dir.joinpath(
            Path("shared_data/sbs_csvs/sbs_index.csv")
        )
        self.class_index_path = base_dir.joinpath(
            Path("shared_data/sbs_csvs/class_index.csv")
        )
        self.ru_user_dict_path = base_dir.joinpath(
            Path("shared_data/russian_words_user_dict.txt")
        )
        self.ru_translation_example_path = base_dir.joinpath(
            Path("shared_data/rus/ru_translation_examples.csv")
        )
        self.ta_translation_example_path = base_dir.joinpath(
            Path("shared_data/tamil/ta_translation_examples.csv")
        )
        self.sbs_archive = base_dir.joinpath(
            Path("shared_data/sbs_csvs/sbs_archive.tsv")
        )
        self.pat_links_path = base_dir.joinpath(
            Path("shared_data/sbs_csvs/pat_links.tsv")
        )
        self.dhp_translations_path = base_dir.joinpath(
            Path("shared_data/sbs_csvs/dhp_translations.tsv")
        )

        self.pali_class_grammar_data_dir = base_dir.joinpath(
            Path("shared_data/pali_class/grammar/")
        )

        self.internal_tests_path = base_dir.joinpath(
            Path("db_tests/dps_internal_tests.tsv")
        )

        # backup_tsv folder
        self.ru_root_path = base_dir / "db/backup_tsv/ru_roots.tsv"
        self.russian_path = base_dir / "db/backup_tsv/russian.tsv"
        self.sbs_path = base_dir / "db/backup_tsv/sbs.tsv"
        self.tamil_path = base_dir / "db/backup_tsv/tamil.tsv"

        # temp
        self.temp_dir = base_dir / "temp/"
        self.text_to_add_path = base_dir.joinpath(Path("temp/text.txt"))
        self.ai_translated_dir = base_dir.joinpath(Path("temp/ai_translated"))
        self.ru_apply_path = base_dir.joinpath(Path("temp/ru_apply.csv"))

        # /temp/anki csvs
        self.anki_csvs_dir = base_dir.joinpath(Path("temp/anki_csvs/"))
        self.pali_class_dir = base_dir.joinpath(Path("temp/anki_csvs/pali_class/"))
        self.pali_class_grammar_dir = base_dir.joinpath(
            Path("temp/anki_csvs/pali_class/grammar/")
        )

        self.ai_for_batch_api_dir = base_dir.joinpath(Path("temp/ai_for_batch_api/"))
        self.ai_from_batch_api_dir = base_dir.joinpath(Path("temp/ai_from_batch_api/"))
        self.ai_processed_ids_json = base_dir.joinpath(
            Path("temp/ai_from_batch_api/processed_ids.json")
        )

        self.ai_meaning_checked = base_dir.joinpath(
            Path("temp/ai_meaning_check/checked_ids.json")
        )
        self.ai_meaning_raw_checked = base_dir.joinpath(
            Path("temp/ai_meaning_raw_check/checked_ids.json")
        )
        self.ai_russian_grammar_meaning_raw_checked = base_dir.joinpath(
            Path("temp/ai_russian_grammar_meaning_raw_check/checked_ids.json")
        )
        self.ai_meaning_lit_checked = base_dir.joinpath(
            Path("temp/ai_meaning_lit_check/checked_ids.json")
        )
        self.ai_notes_checked = base_dir.joinpath(
            Path("temp/ai_notes_check/checked_ids.json")
        )
        self.ai_notes_raw_checked = base_dir.joinpath(
            Path("temp/ai_notes_raw_check/checked_ids.json")
        )

        self.ai_meaning_report_dir = base_dir.joinpath(Path("temp/ai_meaning_check/"))
        self.ai_meaning_raw_report_dir = base_dir.joinpath(
            Path("temp/ai_meaning_raw_check/")
        )
        self.ai_russian_grammar_meaning_raw_report_dir = base_dir.joinpath(
            Path("temp/ai_russian_grammar_meaning_raw_check/")
        )
        self.ai_meaning_lit_report_dir = base_dir.joinpath(
            Path("temp/ai_meaning_lit_check/")
        )
        self.ai_notes_report_dir = base_dir.joinpath(Path("temp/ai_notes_check/"))
        self.ai_notes_raw_report_dir = base_dir.joinpath(
            Path("temp/ai_notes_raw_check/")
        )

        # /gui2
        self.history_json_path: Path = base_dir.joinpath(
            Path("gui2/data/dps_history.json")
        )
        self.example_stash_json_path: Path = base_dir.joinpath(
            Path("gui2/data/dps_example_stash.json")
        )
        self.addition_replaced_json_path: Path = base_dir.joinpath(
            Path("gui2/data/addition_replaced.json")
        )
        self.addition_processed_json_path: Path = base_dir.joinpath(
            Path("gui2/data/addition_processed.json")
        )
        self.corrections_processed_json_path: Path = base_dir.joinpath(
            Path("gui2/data/corrections_processed.json")
        )

        # .. external
        self.sbs_anki_style_dir = base_dir.joinpath(
            Path("../sasanarakkha/study-tools/docs/5-anki/field-lists")
        )
        self.sbs_anki_templates_dir = base_dir.joinpath(
            Path("../sasanarakkha/study-tools/docs/5-anki/templates/")
        )
        self.pat_source_path = base_dir.joinpath(
            Path("../sasanarakkha/study-tools/data/patimokkha_word_by_word.tsv")
        )

        if create_dirs:
            self.create_dirs()

    def create_dirs(self) -> None:
        for d in [
            self.anki_csvs_dir,
            self.pali_class_dir,
            self.pali_class_grammar_dir,
            self.ai_for_batch_api_dir,
            self.ai_from_batch_api_dir,
            self.ai_translated_dir,
            self.temp_dir,
        ]:
            d.mkdir(parents=True, exist_ok=True)
