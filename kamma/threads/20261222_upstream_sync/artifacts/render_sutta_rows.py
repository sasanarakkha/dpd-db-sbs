"""Check that the RU and SBS GoldenDict headword templates show the ePitaka and SC Now rows; opens no database."""

import sys
from pathlib import Path
from types import SimpleNamespace

from jinja2 import ChainableUndefined, Environment, FileSystemLoader

from db.models import SuttaInfo
from tools.printer import printer as pr

REPO = Path(__file__).resolve().parents[4]
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "exporter/goldendict"
TEMPLATES: dict[str, tuple[str, str]] = {
    "RU": ("ru_components/templates/dpd_headword_ru.jinja", "Открыть в ePitaka"),
    "SBS": ("sbs_templates/dpd_headword_sbs.jinja", "Open in ePitaka"),
}


def make_sutta(dpd_code: str, dpd_sutta: str, sc_code: str, vagga: str) -> SuttaInfo:
    su = SuttaInfo()
    # the database stores empty strings, not None
    for column in SuttaInfo.__table__.columns:
        setattr(su, column.name, "")
    su.dpd_code = dpd_code
    su.dpd_sutta = dpd_sutta
    su.dpd_sutta_var = ""
    su.sc_code = sc_code
    su.cst_code = dpd_code
    su.cst_vagga = su.sc_vagga = su.bjt_vagga = vagga
    return su


def render(template_path: Path, su: SuttaInfo | None) -> str:
    env = Environment(
        loader=FileSystemLoader(template_path.parent),
        trim_blocks=True,
        lstrip_blocks=True,
        undefined=ChainableUndefined,
    )
    i = SimpleNamespace(
        id=1,
        pos="nt",
        lemma_1="test",
        lemma_1_="test",
        lemma_clean="test",
        needs_sutta_info_button=su is not None,
    )
    return env.get_template(template_path.name).render(d=SimpleNamespace(i=i, su=su))


def in_order(html: str, labels: list[str]) -> bool:
    places = [html.find(label) for label in labels]
    return -1 not in places and places == sorted(places)


def main() -> None:
    sutta = make_sutta("AN4.126", "dutiyamettāsutta", "AN4.126", "3. Bhayavaggo")
    group = make_sutta("SN1", "devatāsaṃyutta", "SN1.1", "1. Naḷavaggo")
    failed = 0
    for name, (rel, link_text) in TEMPLATES.items():
        full = render(ROOT / rel, sutta)
        group_page = render(ROOT / rel, group)
        plain = render(ROOT / rel, None)
        epitaka = (
            '<a href="https://epitaka.org/app/sutta?code=an4.126" '
            f'target="_blank">{link_text}</a>'
        )
        checks: dict[str, bool] = {
            "sutta: ePitaka link": full.count(epitaka) == 1,
            "sutta: SC Now link": full.count(
                'href="https://suttacentral.now/an4.126/en/sujato"'
            )
            == 1,
            "sutta: ePitaka row place": in_order(
                full, ["Tipiṭaka Pāḷi Reader", "ePitaka", "TipitakaPali.org"]
            ),
            "sutta: SC Now row place": in_order(
                full, ["SC Express", "SC Now", "SC Voice"]
            ),
            "sutta: no app link": "epitaka://" not in full,
            "saṃyutta: SC Voice row, no ePitaka row": "SC Voice" in group_page
            and "ePitaka" not in group_page,
            "plain word: neither row": "</body>" in plain
            and "ePitaka" not in plain
            and "SC Now" not in plain,
        }
        for label, ok in checks.items():
            if ok:
                pr.green(f"{name} {label}: ok")
            else:
                failed += 1
                pr.red(f"{name} {label}: FAILED")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
