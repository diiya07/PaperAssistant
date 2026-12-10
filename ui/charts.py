"""Comparison charts. The person picks WHAT to compare and HOW to draw it (a dropdown ranked best to least preferred).

Plotly draws them when installed (rounded bars, the best bar hatched, donut with the total in the middle);
otherwise simple Streamlit charts are used. Every paper-derived label is HTML-escaped because Plotly renders a little HTML.
"""
import html

import streamlit as st

from core.chart_data import (SOURCE_LABELS, SRC_METRICS, SRC_SIMILARITY, SRC_SIZE, HeatmapData, MetricChart,
                             available_sources, chart_types, heatmap_data, metric_chart_data)
from core.compare import Comparison
from core.security import escape_markdown

_SERIES_COLORS = ["#3368A0", "#66A3BF", "#E0A03E", "#4FA38E", "#C8553D",
                  "#8E7DBE", "#1F4468", "#9DBFB8", "#D98E73", "#6B7A8F"]
_INK = "#17304A"
_FONT = dict(family="Inter, system-ui, 'Segoe UI', Roboto, sans-serif", size=15, color=_INK)
_GRID = "rgba(23,48,74,.14)"
_SIZE_MEASURES = {"Words": "words", "Reading time (min)": "minutes", "References found": "refs", "Sections found": "sections"}


def _plotly():
    """The plotly.graph_objects module, or None when plotly is not installed."""
    try:
        import plotly.graph_objects as go
        return go
    except ImportError:
        return None


def _color(i: int) -> str:
    return _SERIES_COLORS[i % len(_SERIES_COLORS)]


def _esc(items):
    return [html.escape(str(x)) for x in items]               # plotly renders a little HTML in labels


def _style(fig, height: int, legend: bool = True, **extra):
    fig.update_layout(height=height, font=_FONT, margin=dict(l=12, r=12, t=18, b=12),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=legend,
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=15)),
                      hoverlabel=dict(font_size=15), **extra)
    for axes in ("update_xaxes", "update_yaxes"):               # readable axis labels (dark, 14px+)
        if hasattr(fig, axes):
            getattr(fig, axes)(tickfont=dict(size=14, color=_INK))
    return fig


def _show(fig) -> None:
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def _round_bars(fig) -> None:
    try:
        fig.update_traces(marker_cornerradius=8, selector=dict(type="bar"))
    except Exception:                                          # older plotly: square bars are fine
        pass


# ------------------------------------------------------------------ figures
def heatmap_figure(go, h: HeatmapData):
    labels = _esc(h.labels)
    fig = go.Figure(go.Heatmap(
        z=h.matrix, x=labels, y=labels, zmin=0, zmax=1, xgap=3, ygap=3,
        colorscale=[[0.0, "#F2EFE7"], [0.5, "#66A3BF"], [1.0, "#1F4468"]],
        text=h.text, texttemplate="%{text}", textfont=dict(size=16),
        hovertemplate="%{y} vs %{x}: %{text}<extra></extra>", colorbar=dict(tickformat=".0%", thickness=14),
    ))
    _style(fig, 170 + 70 * len(h.labels), legend=False, yaxis=dict(autorange="reversed"))
    return fig


def _pattern(shapes, color: str):
    """Hatch for the highlighted bars: the bar keeps its colour and gets white stripes on top."""
    return dict(shape=shapes, bgcolor=color, fgcolor="rgba(255,255,255,.6)", solidity=.35)


def _best_pattern(m: MetricChart, lab: str):
    """Hatch the highest bar of every metric (like the highlighted bar in the reference dashboard)."""
    out = []
    for i in range(len(m.metrics)):
        col = [m.values[x][i] for x in m.labels if m.values[x][i] is not None]
        v = m.values[lab][i]
        out.append("/" if v is not None and col and v == max(col) and len(col) > 1 else "")
    return out


def bar_figure(go, m: MetricChart, horizontal: bool = False):
    names = _esc(m.metrics)
    traces = []
    for i, lab in enumerate(m.labels):
        vals = m.values[lab]
        kw = dict(name=html.escape(lab), marker=dict(color=_color(i), pattern=_pattern(_best_pattern(m, lab), _color(i))),
                  text=[f"{v:.0%}" if v is not None else "" for v in vals], textposition="outside", textfont=dict(size=14),
                  hovertemplate="%{text}<extra>" + html.escape(lab) + "</extra>")
        traces.append(go.Bar(x=vals, y=names, orientation="h", **kw) if horizontal else go.Bar(x=names, y=vals, **kw))
    fig = go.Figure(traces)
    axis = dict(range=[0, 1.12], tickformat=".0%", gridcolor=_GRID)
    fig.update_layout(barmode="group", bargap=.28, bargroupgap=.08)
    _style(fig, 340 + (60 * len(m.metrics) * len(m.labels) // 3 if horizontal else 0),
           **({"xaxis": axis, "yaxis": dict(autorange="reversed")} if horizontal else {"yaxis": axis}))
    _round_bars(fig)
    return fig


def line_figure(go, m: MetricChart):
    names = _esc(m.metrics)
    fig = go.Figure([go.Scatter(name=html.escape(lab), x=names, y=m.values[lab], mode="lines+markers", connectgaps=False,
                                line=dict(color=_color(i), width=3), marker=dict(size=10))
                     for i, lab in enumerate(m.labels)])
    _style(fig, 340, yaxis=dict(range=[0, 1.05], tickformat=".0%", gridcolor=_GRID))
    return fig


def radar_figure(go, m: MetricChart):
    names = _esc(m.metrics)
    fig = go.Figure([go.Scatterpolar(r=m.values[lab] + m.values[lab][:1], theta=names + names[:1], fill="toself",
                                     name=html.escape(lab), line=dict(color=_color(i), width=3), opacity=.75)
                     for i, lab in enumerate(m.labels)])
    _style(fig, 440, polar=dict(radialaxis=dict(range=[0, 1], tickformat=".0%", gridcolor=_GRID)))
    fig.update_layout(margin=dict(l=40, r=40, t=40, b=20))
    return fig


def metric_heatmap_figure(go, m: MetricChart):
    z = [[m.values[lab][i] for i in range(len(m.metrics))] for lab in m.labels]
    text = [[f"{v:.0%}" if v is not None else "n/a" for v in row] for row in z]
    fig = go.Figure(go.Heatmap(z=z, x=_esc(m.metrics), y=_esc(m.labels), zmin=0, zmax=1, xgap=3, ygap=3,
                               colorscale=[[0.0, "#F2EFE7"], [0.5, "#66A3BF"], [1.0, "#1F4468"]],
                               text=text, texttemplate="%{text}", textfont=dict(size=16),
                               hovertemplate="%{y}, %{x}: %{text}<extra></extra>", colorbar=dict(tickformat=".0%", thickness=14)))
    _style(fig, 160 + 70 * len(m.labels), legend=False, yaxis=dict(autorange="reversed"))
    return fig


def similarity_bar_figure(go, h: HeatmapData, horizontal: bool = False):
    labels = _esc(h.labels)
    traces = []
    for i, lab in enumerate(h.labels):
        vals = [None if j == i else h.matrix[i][j] for j in range(len(labels))]
        kw = dict(name=html.escape(lab), marker_color=_color(i), text=[f"{v:.0%}" if v is not None else "" for v in vals],
                  textposition="outside", textfont=dict(size=14))
        traces.append(go.Bar(x=vals, y=labels, orientation="h", **kw) if horizontal else go.Bar(x=labels, y=vals, **kw))
    fig = go.Figure(traces)
    axis = dict(range=[0, 1.12], tickformat=".0%", gridcolor=_GRID)
    fig.update_layout(barmode="group", bargap=.28)
    _style(fig, 340 + (40 * len(labels) * len(labels) // 2 if horizontal else 0),
           **({"xaxis": axis, "yaxis": dict(autorange="reversed")} if horizontal else {"yaxis": axis}))
    _round_bars(fig)
    return fig


def size_figure(go, kind: str, labels, values, measure: str):
    names = _esc(labels)
    if kind == "donut":
        fig = go.Figure(go.Pie(labels=names, values=values, hole=.62, sort=False, textinfo="percent", textfont=dict(size=15),
                               marker=dict(colors=[_color(i) for i in range(len(names))], line=dict(color="#FFFFFF", width=3)),
                               hovertemplate="%{label}: %{value:,} (%{percent})<extra></extra>"))
        fig.add_annotation(text=f"<b>{sum(values):,}</b><br>{html.escape(measure)}", showarrow=False, font=dict(size=17, color=_INK))
        _style(fig, 380, legend=True, legend_orientation="v", legend_x=1.02, legend_y=.5, legend_yanchor="middle")
        fig.update_layout(margin=dict(l=12, r=170, t=18, b=12))
        return fig
    colors = [_color(i) for i in range(len(names))]
    top = max(values) if values else 0
    if kind == "line":
        fig = go.Figure(go.Scatter(x=names, y=values, mode="lines+markers+text", text=[f"{v:,}" for v in values],
                                   textposition="top center", textfont=dict(size=14), line=dict(color=_color(0), width=3), marker=dict(size=11)))
        return _style(fig, 340, legend=False, yaxis=dict(gridcolor=_GRID, rangemode="tozero"))
    pattern = ["/" if v == top and len(values) > 1 else "" for v in values]
    bar = dict(marker=dict(color=colors, pattern=dict(shape=pattern, bgcolor=colors, fgcolor="rgba(255,255,255,.6)", solidity=.35)),
               text=[f"{v:,}" for v in values], textposition="outside", textfont=dict(size=14),
               hovertemplate="%{text}<extra></extra>")
    if kind == "hbar":
        fig = go.Figure(go.Bar(x=values, y=names, orientation="h", **bar))
        _style(fig, 140 + 70 * len(names), legend=False, xaxis=dict(gridcolor=_GRID), yaxis=dict(autorange="reversed"))
    else:
        fig = go.Figure(go.Bar(x=names, y=values, **bar))
        _style(fig, 340, legend=False, yaxis=dict(gridcolor=_GRID))
    fig.update_layout(bargap=.35)
    _round_bars(fig)
    return fig


# ------------------------------------------------------------------ page section
def _size_values(papers, measure: str):
    key = _SIZE_MEASURES[measure]
    out = []
    for p in papers:
        if key == "words":
            out.append(int(p.word_count))
        elif key == "minutes":
            out.append(int(p.insights.reading_minutes))
        elif key == "refs":
            out.append(int(p.references.count) if p.references else 0)
        else:
            out.append(len(p.sections_found) if p.has_sections else 0)
    return out


def _fallback_metrics(m: MetricChart, kind: str) -> None:
    data = {"metric": m.metrics, **{lab: m.values[lab] for lab in m.labels}}
    (st.line_chart if kind == "line" else st.bar_chart)(data, x="metric", y=list(m.labels))


def render_comparison_charts(c: Comparison, papers=None) -> None:
    """papers: the PaperAnalysis objects behind c (same order). Needed for the 'length and reading effort' data."""
    go = _plotly()
    h, m = heatmap_data(c), metric_chart_data(c)
    sources = available_sources(m is not None, len(c.labels))
    with st.container(border=True, key="visual-analytics"):
        st.markdown("##### Visual comparison")
        st.markdown("Choose what to compare and how to draw it. Chart types are listed from most to least recommended for your data.")
        c_src, c_type = st.columns(2, gap="large")
        with c_src:
            source = st.selectbox("What to compare", sources, key="chart_source", format_func=lambda s: SOURCE_LABELS[s])
        if go is None:
            st.caption("Showing simple charts. For the full interactive charts run: pip install plotly")
        types = chart_types(source, bool(m is not None and m.radar_ok))
        with c_type:
            kind = st.selectbox("Chart type (best choice first)", [t for t, _ in types], key=f"chart_type_{source}",
                                format_func=dict(types).get)
        if m is None and SRC_METRICS not in sources:
            st.caption("No scores between 0 and 1 (or 0% to 100%) were detected, so score charts are not offered.")

        if source == SRC_METRICS and m is not None:
            if go is None:
                _fallback_metrics(m, kind)
            else:
                fig = {"grouped_bar": lambda: bar_figure(go, m), "hbar": lambda: bar_figure(go, m, True),
                       "line": lambda: line_figure(go, m), "heatmap": lambda: metric_heatmap_figure(go, m),
                       "radar": lambda: radar_figure(go, m.complete())}[kind]()
                _show(fig)
            st.caption("Hatched bar = highest score for that metric. A missing bar means the result was not detected. "
                       "Papers may use different datasets or setups, so compare with care.")
            if m.excluded:
                st.caption(escape_markdown("Not charted (outside 0-1 range): " + ", ".join(m.excluded)[:200]))
        elif source == SRC_SIZE and papers:
            measure = st.radio("Measure", list(_SIZE_MEASURES), horizontal=True, key="chart_size_measure")
            values = _size_values(papers, measure)
            if go is None:
                st.bar_chart({"paper": list(c.labels), measure: values}, x="paper", y=measure)
            else:
                _show(size_figure(go, kind, list(c.labels), values, measure))
            if max(values or [0]) == 0:
                st.caption("None of the papers reported this measure.")
        else:
            st.caption("Text similarity, 0 to 100%. Higher means more shared wording and topics. It is a screening signal, "
                       "not proof that the studies agree.")
            if go is None:
                st.dataframe([{"Paper": lab, **{o: t for o, t in zip(h.labels, row)}} for lab, row in zip(h.labels, h.text)],
                             hide_index=True, use_container_width=True)
            elif kind == "heatmap":
                _show(heatmap_figure(go, h))
            else:
                _show(similarity_bar_figure(go, h, kind == "hbar"))
