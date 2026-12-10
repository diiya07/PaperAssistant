"""Comparison chart data (pure) and the chart renderer with and without plotly."""
import pytest
import sys, pathlib, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from dataclasses import replace
from core.chart_data import heatmap_data, metric_chart_data, parse_metric_value
from core.compare import compare_papers
from core.pipeline import analyze_document
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.sample_papers import PAPER_B, PAPER_C
from tests.ui_stub import installed

_A = lambda t, n: analyze_document(validate_upload(n, t.encode()))
A, B, C = _A(SAMPLE, "a.txt"), _A(PAPER_B, "b.txt"), _A(PAPER_C, "c.txt")
CMP = compare_papers([A, B, C])


def _cmp(rows):
    return replace(CMP, labels=["P1", "P2"], names=["a", "b"], similarity=[[1, .5], [.5, 1]], metric_rows=rows)


def test_parse_metric_value_puts_scores_on_one_scale_and_rejects_others():
    assert parse_metric_value("96.4%") == 0.964 and parse_metric_value("0.95") == 0.95 and parse_metric_value("94%") == 0.94
    assert parse_metric_value("0.95 \u00b1 0.02") == 0.95 and parse_metric_value("1") == 1.0 and parse_metric_value(".5") == 0.5
    for bad in ("12.5", "150%", "\u2014", "", None, "abc", "-0.2", "1e5"):
        assert parse_metric_value(bad) is None, bad


def test_heatmap_data_is_clamped_and_labelled():
    h = heatmap_data(replace(CMP, similarity=[[1.0, 1.0000001], [-0.0001, 1.0]]))
    assert h.matrix == [[1.0, 1.0], [0.0, 1.0]] and h.text[0][1] == "100%" and h.labels == CMP.labels
    full = heatmap_data(CMP)
    assert len(full.matrix) == 3 and all(len(r) == 3 for r in full.matrix)


def test_metric_chart_keeps_only_honest_scores_and_lists_the_rest():
    rows = [{"Metric": "accuracy", "P1": "96.4%", "P2": "0.91"},
            {"Metric": "F1", "P1": "0.95", "P2": "\u2014"},
            {"Metric": "RMSE", "P1": "12.5", "P2": "3.1"},
            {"Metric": "mixed", "P1": "0.9", "P2": "40"}]
    m = metric_chart_data(_cmp(rows))
    assert m.metrics == ["accuracy", "F1"] and m.values == {"P1": [0.964, 0.95], "P2": [0.91, None]}
    assert m.excluded == ["RMSE", "mixed"]
    assert m.complete().metrics == ["accuracy"] and not m.radar_ok


def test_radar_needs_three_shared_metrics_and_two_papers():
    rows = [{"Metric": n, "P1": "90%", "P2": "80%"} for n in ("accuracy", "F1", "precision", "recall")]
    m = metric_chart_data(_cmp(rows))
    assert m.radar_ok and len(m.complete().metrics) == 4
    assert not metric_chart_data(_cmp(rows[:2])).radar_ok


def test_no_metrics_and_empty_rows_give_none_and_the_metric_count_is_capped():
    assert metric_chart_data(_cmp([])) is None
    assert metric_chart_data(_cmp([{"Metric": "RMSE", "P1": "12.5", "P2": "9"}])) is None
    many = [{"Metric": f"m{i}", "P1": "50%", "P2": "60%"} for i in range(30)]
    assert len(metric_chart_data(_cmp(many)).metrics) == 8


def _fake_plotly():
    made = []

    class Obj:
        def __init__(self, *a, **k):
            made.append((type(self).__name__, a, k))
    class Figure(Obj):
        def update_layout(self, **k):
            made.append(("layout", (), k))
    go = types.ModuleType("plotly.graph_objects")
    go.Figure, go.Heatmap, go.Bar, go.Scatterpolar = Figure, type("Heatmap", (Obj,), {}), type("Bar", (Obj,), {}), type("Scatterpolar", (Obj,), {})
    pkg = types.ModuleType("plotly")
    pkg.graph_objects = go
    return pkg, go, made


def _render(cmp, plotly_modules):
    saved = {k: sys.modules.get(k) for k in ("plotly", "plotly.graph_objects")}
    sys.modules.update(plotly_modules)
    try:
        with installed() as st:
            from ui.charts import render_comparison_charts
            render_comparison_charts(cmp)
            return st
    finally:
        for k, v in saved.items():
            sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v)


def test_without_plotly_the_charts_fall_back_to_plain_streamlit():
    st = _render(CMP, {"plotly": None, "plotly.graph_objects": None})
    assert not st.called("plotly_chart") and (st.called("dataframe") or st.called("bar_chart"))
    assert any("pip install plotly" in a[0] for a, _ in st.called("caption"))


def test_with_a_plotly_module_the_chosen_figure_is_built_from_the_data():
    """One chart at a time: the first (recommended) choice is a grouped bar chart of the reported scores."""
    pkg, go, made = _fake_plotly()
    rows = [{"Metric": n, "P1": "90%", "P2": "80%"} for n in ("accuracy", "F1", "<b>x</b>")]
    st = _render(_cmp(rows), {"plotly": pkg, "plotly.graph_objects": go})
    assert len(st.called("plotly_chart")) == 1 and not st.called("dataframe")
    labels = [k["x"] for n, a, k in made if n == "Bar"][0]
    assert "&lt;b&gt;x&lt;/b&gt;" in labels                              # metric names are HTML-escaped for plotly
    selects = {a[0]: a[1] for a, _ in st.called("selectbox")}
    assert "Chart type (best choice first)" in selects and selects["Chart type (best choice first)"][0] == "grouped_bar"


def test_real_plotly_builds_all_figures_when_installed():
    try:
        import plotly.graph_objects as go
    except ImportError:
        pytest.skip("plotly is not installed")
    from ui.charts import bar_figure, heatmap_figure, radar_figure
    rows = [{"Metric": n, "P1": "90%", "P2": "80%"} for n in ("accuracy", "F1", "precision")]
    m = metric_chart_data(_cmp(rows))
    for fig in (heatmap_figure(go, heatmap_data(_cmp(rows))), bar_figure(go, m), radar_figure(go, m)):
        assert fig.to_dict()["data"]
