#!/usr/bin/env python3

"""Bundle the exported RU-DPD GoldenDict folders and MDict files into two zips for the release."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from tools.paths_ru import RuPaths
from tools.printer import printer as pr


def zip_goldendict(rupth: RuPaths) -> None:
    """Zip up the five dirs for goldendict"""
    pr.green_tmr("zipping ru goldendict")

    input_dirs = [
        (rupth.dpd_goldendict_dir, "ru-dpd"),
        (rupth.dpd_grammar_goldendict_dir, "ru-dpd-grammar"),
        (rupth.dpd_deconstructor_goldendict_dir, "ru-dpd-deconstructor"),
        (rupth.dpd_deconstructor_goldendict_dir2, "ru-dpd-deconstructor2"),
        (rupth.dpd_variants_goldendict_dir, "dpd-variants"),
    ]

    missing = [input_dir for input_dir, _ in input_dirs if not input_dir.exists()]
    if missing:
        pr.no("error")
        for input_dir in missing:
            pr.red(f"ru-dpd dir not found: {input_dir}")
        return

    with ZipFile(
        rupth.dpd_goldendict_zip_path, "w", compression=ZIP_DEFLATED, compresslevel=5
    ) as output_zip:
        for input_dir, dir_name in input_dirs:
            for file_path in input_dir.rglob("*"):
                if file_path.is_file():
                    archive_name = Path(dir_name) / file_path.relative_to(input_dir)
                    output_zip.write(file_path, archive_name)

    pr.yes("ok")


def zip_mdict(rupth: RuPaths) -> None:
    """Zipping up MDict files for sharing."""
    pr.green_tmr("zipping ru mdict")

    mdict_files = [
        rupth.dpd_mdx_path,
        rupth.dpd_mdd_path,
        rupth.dpd_deconstructor_mdx_path,
        rupth.dpd_deconstructor_mdd_path,
        rupth.dpd_grammar_mdx_path,
        rupth.dpd_grammar_mdd_path,
        rupth.dpd_variants_mdx_path,
        rupth.dpd_variants_mdd_path,
    ]

    missing = [mdict_file for mdict_file in mdict_files if not mdict_file.exists()]
    if missing:
        pr.no("error")
        for mdict_file in missing:
            pr.red(f"mdict file not found: {mdict_file}")
        return

    with ZipFile(
        rupth.dpd_mdict_zip_path, "w", compression=ZIP_DEFLATED, compresslevel=5
    ) as mdict_zip:
        for mdict_file in mdict_files:
            mdict_zip.write(mdict_file, mdict_file.name)

    pr.yes("ok")


def main() -> None:
    pr.tic()
    pr.yellow_title("rezipping ru goldendict and mdict")
    rupth = RuPaths()
    zip_goldendict(rupth)
    zip_mdict(rupth)
    pr.toc()


if __name__ == "__main__":
    main()
