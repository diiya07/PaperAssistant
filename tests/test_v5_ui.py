"""Chart choices, Word download of selected content, listen player safety, and the removed 'reviewed' status."""
import io
import json
import re
import sys
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.chart_data import (SRC_METRICS, SRC_SIMILARITY, SRC_SIZE, MetricChart, available_sources, chart_types)
from core.export_docx import build_selected_docx
from ui.listen import _js_string, build_listen_page
from ui.welcome import kpi_cards


def test_chart_types_are_ranked_best_first_and_default_is_recommended():
    for src in (SRC_METRICS, SRC_SIZE, SRC_SIMILARITY):
        opts = chart_types(src, radar_ok=True)
        assert opts and "(recommended)" in opts[0][1]
        assert all("(recommended)" not in label for _, label in opts[1:])
    ids = [i for i, _ in chart_types(SRC_METRICS, radar_ok=True)]
    assert ids == ["grouped_bar", "radar", "hbar", "heatmap", "line"]


def test_radar_is_offered_only_when_the_data_supports_it():
    assert "radar" not in [i for i, _ in chart_types(SRC_METRICS, radar_ok=False)]
    assert chart_types("nonsense") == []


def test_sources_depend_on_what_was_found():
    assert available_sources(True, 3) == [SRC_METRICS, SRC_SIZE, SRC_SIMILARITY]
    assert available_sources(False, 3) == [SRC_SIZE, SRC_SIMILARITY]
    assert available_sources(False, 1) == [SRC_SIZE]


def test_selected_docx_contains_only_the_chosen_content():
    from docx import Document
    data = build_selected_docx([{"title": "Paper A", "sections": [
        {"heading": "Summary", "body": "First line.\n\nSecond line."}, {"heading": "Gaps", "body": ["one", "two"]}]}])
    assert data[:2] == b"PK"
    text = "\n".join(p.text for p in Document(io.BytesIO(data)).paragraphs)
    assert "Paper A" in text and "Second line." in text and "two" in text
    with pytest.raises(ValueError):
        build_selected_docx([])


def test_listen_text_cannot_break_out_of_the_script():
    evil = '</script><script>alert(1)</script><!-- & "quotes" \u2028'
    lit = _js_string(evil)
    assert "<" not in lit and ">" not in lit and "&" not in lit
    assert json.loads(lit.replace("\\u003c", "<").replace("\\u003e", ">").replace("\\u0026", "&")) == evil
    page = build_listen_page(evil)
    assert page.count("<script>") == 1 and page.count("</script>") == 1
    assert "const TEXT =" in page and "textContent" in page and "innerHTML = TEXT" not in page


def test_listen_text_is_capped():
    assert len(re.findall("a", build_listen_page("a" * 50000))) < 20000


def test_kpi_cards_no_longer_mention_review_status():
    html = kpi_cards(3)
    assert "Reviewed" not in html and "reading time" not in html.lower() and "Words analyzed" not in html and "Papers loaded" in html


def test_status_feature_is_gone():
    assert not (ROOT / "ui" / "notes.py").exists()
    for f in (ROOT / "app.py", ROOT / "ui" / "sidebar.py"):
        assert "paper_status" not in f.read_text(encoding="utf-8")


def test_figures_build_for_every_type():
    go = pytest.importorskip("plotly.graph_objects")
    from ui import charts
    m = MetricChart(["accuracy", "f1", "recall"], ["A", "B"], {"A": [.9, .8, .7], "B": [.85, None, .75]})
    full = m.complete()
    assert full.metrics == ["accuracy", "recall"] and not m.radar_ok
    for fn in (charts.bar_figure, charts.line_figure, charts.metric_heatmap_figure):
        assert fn(go, m).data
    assert charts.bar_figure(go, m, True).data
    m3 = MetricChart(["a", "b", "c"], ["A", "B"], {"A": [.9, .8, .7], "B": [.85, .6, .75]})
    assert m3.radar_ok and charts.radar_figure(go, m3.complete()).data
    for kind in ("bar", "hbar", "donut", "line"):
        assert charts.size_figure(go, kind, ["A", "B"], [100, 250], "Words").data
    assert "&lt;b&gt;" in charts._esc(["<b>"])[0]
