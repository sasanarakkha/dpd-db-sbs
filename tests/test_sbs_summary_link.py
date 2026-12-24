"""Guard that the SBS GoldenDict heading summary shows the meaning without a sutta link."""

from pathlib import Path

TEMPLATE: Path = (
    Path(__file__).resolve().parent.parent
    / "exporter/goldendict/sbs_templates/dpd_headword_sbs.jinja"
)


def test_summary_meaning_is_not_linked() -> None:
    source = TEMPLATE.read_text(encoding="utf-8")
    summary = source.split('<div class="dpd">', 1)[1].split("</div>", 1)[0]

    assert "d.meaning_combo_html" in summary
    assert "d.su.tbw" not in summary
    assert summary.count("<a ") == 1  # only the (cl.N) class link
    assert source.count('href="{{ d.su.tbw }}"') == 1
