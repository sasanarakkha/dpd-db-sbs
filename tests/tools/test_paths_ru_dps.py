"""Tests for the fork's path classes: Russian values win over upstream's, and only the needed folders are made."""

from pathlib import Path

from tools.paths import ProjectPaths
from tools.paths_dps import DPSPaths
from tools.paths_ru import RuPaths


# Names that upstream has too, with another value. One that loses its Russian value
# gives the English path without an error, and an export overwrites the English file.
RUSSIAN_VALUES = {
    "abbreviations_other_tsv_path",
    "abbreviations_tsv_path",
    "bibliography_tsv_path",
    "docs_abbreviations_md_path",
    "docs_bibliography_md_path",
    "docs_changelog_md_path",
    "docs_css_path",
    "docs_css_variables_path",
    "docs_dir",
    "docs_thanks_md_path",
    "dpd_deconstructor_goldendict_dir",
    "dpd_deconstructor_goldendict_dir2",
    "dpd_deconstructor_mdd_path",
    "dpd_deconstructor_mdx_path",
    "dpd_epub_path",
    "dpd_goldendict_dir",
    "dpd_goldendict_zip_path",
    "dpd_grammar_goldendict_dir",
    "dpd_grammar_mdd_path",
    "dpd_grammar_mdx_path",
    "dpd_mdd_path",
    "dpd_mdict_zip_path",
    "dpd_mdx_path",
    "dpd_mobi_path",
    "epub_abbreviations_path",
    "epub_content_opf_path",
    "epub_dir",
    "epub_text_dir",
    "epub_titlepage_path",
    "family_compound_json",
    "family_compound_template_js",
    "family_idiom_json",
    "family_idiom_template_js",
    "family_root_json",
    "family_root_template_js",
    "family_set_json",
    "family_set_template_js",
    "family_word_json",
    "family_word_template_js",
    "feedback_template_js",
    "frequency_template_js",
    "help_tsv_path",
    "main_js_path",
    "mk_docs_yaml",
    "thanks_tsv_path",
}


def made_folders(base_dir: Path) -> set[str]:
    """Folders without subfolders, relative to `base_dir`."""
    folders = [p for p in base_dir.rglob("*") if p.is_dir()]
    return {
        p.relative_to(base_dir).as_posix()
        for p in folders
        if not any(child.is_dir() for child in p.iterdir())
    }


def test_russian_paths_win_over_upstream(tmp_path: Path) -> None:
    ru = RuPaths(tmp_path, create_dirs=False)
    expected = {
        "abbreviations_tsv_path": "shared_data/reference_ru/abbreviations.tsv",
        "docs_dir": "docs_rus",
        "dpd_goldendict_dir": "exporter/share/ru-dpd",
        "dpd_mobi_path": "exporter/share/ru-dpd-kindle.mobi",
        "family_root_json": "exporter/goldendict/ru_components/javascript/ru_family_root_json.js",
        "mk_docs_yaml": "mkdocs_ru.yaml",
    }
    assert {
        name: getattr(ru, name).relative_to(tmp_path).as_posix() for name in expected
    } == expected


def test_only_the_listed_paths_differ_from_upstream(tmp_path: Path) -> None:
    ru = vars(RuPaths(tmp_path, create_dirs=False))
    upstream = vars(ProjectPaths(tmp_path, create_dirs=False))
    assert upstream.keys() <= ru.keys()
    assert {name for name in upstream if ru[name] != upstream[name]} == RUSSIAN_VALUES


def test_russian_paths_make_only_their_folders(tmp_path: Path) -> None:
    RuPaths(tmp_path)
    assert made_folders(tmp_path) == {
        "exporter/kindle/ru_components/epub/OEBPS/Text",
        "exporter/share",
        "temp",
    }


def test_dps_paths_make_the_folders_the_exports_write_into(tmp_path: Path) -> None:
    """The Anki exports write into pali_class/grammar without making it."""
    DPSPaths(tmp_path)
    assert made_folders(tmp_path) == {
        "temp/ai_for_batch_api",
        "temp/ai_from_batch_api",
        "temp/ai_translated",
        "temp/anki_csvs/pali_class/grammar",
    }
