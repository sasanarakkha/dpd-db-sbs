"""Russian file paths: upstream's paths, with only the Russian ones overridden or added."""

import os
from pathlib import Path

from tools.paths import ProjectPaths


class RuPaths(ProjectPaths):
    """A path that is not set here has upstream's (English) value."""

    def __init__(self, base_dir: Path | None = None, create_dirs: bool = True) -> None:
        if base_dir is None:
            # The current working directory of the shell.
            base_dir = Path(os.path.abspath("."))

        # upstream's paths first, without its folders: the lines below override them
        super().__init__(base_dir, create_dirs=False)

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

        # /tsvs/
        self.sets_ru_path = base_dir / "shared_data/rus/sets_ru.tsv"

        # exporter/kindle/
        self.epub_dir = base_dir / "exporter/kindle/ru_components/epub/"

        # exporter/kindle/ru_epub
        self.epub_abbreviations_path = (
            base_dir
            / "exporter/kindle/ru_components/epub/OEBPS/Text/abbreviations.xhtml"
        )
        self.epub_content_opf_path = (
            base_dir / "exporter/kindle/ru_components/epub/OEBPS/content.opf"
        )
        self.epub_text_dir = base_dir / "exporter/kindle/ru_components/epub/OEBPS/Text"
        self.epub_titlepage_path = (
            base_dir / "exporter/kindle/ru_components/epub/OEBPS/Text/titlepage.xhtml"
        )

        #  exporter/goldendict/javascript/
        self.family_compound_json = (
            base_dir
            / "exporter/goldendict/ru_components/javascript/ru_family_compound_json.js"
        )
        self.family_compound_template_js = (
            base_dir
            / "exporter/goldendict/ru_components/javascript/ru_family_compound_template.js"
        )
        self.family_idiom_json = (
            base_dir
            / "exporter/goldendict/ru_components/javascript/ru_family_idiom_json.js"
        )
        self.family_idiom_template_js = (
            base_dir
            / "exporter/goldendict/ru_components/javascript/ru_family_idiom_template.js"
        )
        self.family_root_json = (
            base_dir
            / "exporter/goldendict/ru_components/javascript/ru_family_root_json.js"
        )
        self.family_root_template_js = (
            base_dir
            / "exporter/goldendict/ru_components/javascript/ru_family_root_template.js"
        )
        self.family_set_json = (
            base_dir
            / "exporter/goldendict/ru_components/javascript/ru_family_set_json.js"
        )
        self.family_set_template_js = (
            base_dir
            / "exporter/goldendict/ru_components/javascript/ru_family_set_template.js"
        )
        self.family_word_json = (
            base_dir
            / "exporter/goldendict/ru_components/javascript/ru_family_word_json.js"
        )
        self.family_word_template_js = (
            base_dir
            / "exporter/goldendict/ru_components/javascript/ru_family_word_template.js"
        )
        self.feedback_template_js = (
            base_dir
            / "exporter/goldendict/ru_components/javascript/ru_feedback_template.js"
        )
        self.frequency_template_js = (
            base_dir
            / "exporter/goldendict/ru_components/javascript/ru_frequency_template.js"
        )
        self.main_js_path = (
            base_dir / "exporter/goldendict/ru_components/javascript/ru_main.js"
        )

        # exporter/share
        self.dpd_deconstructor_goldendict_dir = (
            base_dir / "exporter/share/ru-dpd-deconstructor/"
        )
        self.dpd_deconstructor_goldendict_dir2 = (
            base_dir / "exporter/share/ru-dpd-deconstructor2/"
        )
        self.dpd_epub_path = base_dir / "exporter/share/ru-dpd-kindle.epub"
        self.dpd_goldendict_dir = base_dir / "exporter/share/ru-dpd/"
        self.dpd_goldendict_zip_path = base_dir / "exporter/share/ru-dpd-goldendict.zip"
        self.dpd_grammar_goldendict_dir = base_dir / "exporter/share/ru-dpd-grammar/"
        self.dpd_mdict_zip_path = base_dir / "exporter/share/ru-dpd-mdict.zip"
        self.dpd_mobi_path = base_dir / "exporter/share/ru-dpd-kindle.mobi"

        # exporter/share/mdict
        self.dpd_deconstructor_mdd_path = (
            base_dir / "exporter/share/ru-dpd-deconstructor-mdict.mdd"
        )
        self.dpd_deconstructor_mdx_path = (
            base_dir / "exporter/share/ru-dpd-deconstructor-mdict.mdx"
        )
        self.dpd_grammar_mdd_path = base_dir / "exporter/share/ru-dpd-grammar-mdict.mdd"
        self.dpd_grammar_mdx_path = base_dir / "exporter/share/ru-dpd-grammar-mdict.mdx"
        self.dpd_mdd_path = base_dir / "exporter/share/ru-dpd-mdict.mdd"
        self.dpd_mdx_path = base_dir / "exporter/share/ru-dpd-mdict.mdx"

        # exporter/webapp
        self.webapp_ru_templates_dir = base_dir / "exporter/webapp/ru_templates"
        self.webapp_sbs_templates_dir = base_dir / "exporter/webapp/sbs_templates"

        # webapp template names as constants
        self.template_rpd_summary = "rpd_summary.html"
        self.template_rpd = "rpd.html"

        # tpr
        self.tpr_with_rus_path = (
            base_dir / "resources/tpr_downloads/release_zips/dpd_with_rus.zip"
        )

        # resources/sc-data/dictionaries/simple/ru
        self.sc_pli2ru_dpd_json = (
            base_dir / "resources/sc-data/dictionaries/simple/ru/pli2ru_dpd.json"
        )

        # resources/fdg_dpd
        self.fdg_dpd_ebts_js_ru_path = (
            base_dir / "resources/fdg_dpd/assets/standalone-dpd/ru/dpd_ebts.js"
        )

        # ru_docs
        self.mk_docs_yaml = base_dir / "mkdocs_ru.yaml"
        self.docs_css_path = base_dir / "docs_rus/stylesheets/extra.css"
        self.docs_css_variables_path = (
            base_dir / "docs_rus/stylesheets/dpd-variables.css"
        )
        self.docs_dir = base_dir / "docs_rus/"
        self.docs_bibliography_md_path = base_dir / "docs_rus/bibliography.md"
        self.docs_abbreviations_md_path = base_dir / "docs_rus/abbreviations.md"
        self.docs_changelog_md_path = base_dir / "docs_rus/changelog.md"
        self.docs_thanks_md_path = base_dir / "docs_rus/thanks.md"

        if create_dirs:
            self.create_dirs()

    def create_dirs(self) -> None:
        for d in [
            self.share_dir,
            self.epub_dir,
            self.epub_text_dir,
            self.temp_dir,
        ]:
            d.mkdir(parents=True, exist_ok=True)
