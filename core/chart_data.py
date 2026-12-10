"""Data for the comparison charts (similarity heatmap, metric bars and radar). Pure Python: no plotting library.

Metric values are put on one 0 to 1 scale only when that is honest: "96.4%" becomes 0.964 and "0.95" stays 0.95.
Values that are not scores between 0 and 1 (an error in metres, a loss of 12.5) are left out and listed, because
bars of different units on one axis would mislead.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from core.compare import Comparison

MAX_METRICS = 8
_NUM = re.compile(r"^\s*(\d{1,3}(?:\.\d+)?|\.\d+)\s*(%?)(?![A-Za-z0-9])")


@dataclass(frozen=True)
class HeatmapData:
    labels: List[str]
    matrix: List[List[float]]
    text: List[List[str]]


@dataclass(frozen=True)
class MetricChart:
    metrics: List[str]
    labels: List[str]
    values: Dict[str, List[Optional[float]]]               # paper label -> one value (0 to 1) per metric, None if absent
    excluded: List[str] = field(default_factory=list)      # metrics not on a 0 to 1 scale

    def complete(self) -> "MetricChart":
        """Only the metrics that every paper reports (a radar chart cannot show gaps honestly)."""
        keep = [i for i in range(len(self.metrics)) if all(v[i] is not None for v in self.values.values())]
        return MetricChart([self.metrics[i] for i in keep], self.labels,
                           {k: [v[i] for i in keep] for k, v in self.values.items()}, self.excluded)

    @property
    def radar_ok(self) -> bool:
        return len(self.labels) >= 2 and len(self.complete().metrics) >= 3


def heatmap_data(c: Comparison) -> HeatmapData:
    matrix = [[max(0.0, min(1.0, float(v))) for v in row] for row in c.similarity]
    return HeatmapData(list(c.labels), matrix, [[f"{v:.0%}" for v in row] for row in matrix])


def parse_metric_value(text: str) -> Optional[float]:
    """0 to 1 value of strings such as '96.4%', '0.95' or '0.95 +/- 0.02'. None when it is not such a score."""
    m = _NUM.match(text or "")
    if not m:
        return None
    value = float(m.group(1))
    if m.group(2):
        value /= 100.0
    value = round(value, 6)                               # 96.4% -> 0.964, not 0.9640000000000001
    return value if 0.0 <= value <= 1.0 else None


def metric_chart_data(c: Comparison, max_metrics: int = MAX_METRICS) -> Optional[MetricChart]:
    metrics: List[str] = []
    cols: Dict[str, List[Optional[float]]] = {lab: [] for lab in c.labels}
    excluded: List[str] = []
    for row in c.metric_rows:
        parsed = {lab: parse_metric_value(row.get(lab, "")) for lab in c.labels}
        shown = [row.get(lab, "") for lab in c.labels if row.get(lab, "") not in ("", "\u2014")]
        if any(v is not None for v in parsed.values()) and all(parse_metric_value(s) is not None for s in shown):
            if len(metrics) < max_metrics:
                metrics.append(str(row.get("Metric", "")))
                for lab in c.labels:
                    cols[lab].append(parsed[lab])
        elif shown:
            excluded.append(str(row.get("Metric", "")))
    if not metrics:
        return None
    return MetricChart(metrics, list(c.labels), cols, excluded)


# ------------------------------------------------------------------ chart choices (best first)
SRC_METRICS, SRC_SIZE, SRC_SIMILARITY = "metrics", "size", "similarity"
SOURCE_LABELS = {
    SRC_METRICS: "Reported metric scores",
    SRC_SIZE: "Paper length and reading effort",
    SRC_SIMILARITY: "Topic similarity between papers",
}
_TYPE_LABELS = {
    "grouped_bar": "Grouped bar chart: best for side-by-side comparison",
    "radar": "Radar chart: best for the overall shape of each paper",
    "hbar": "Horizontal bar chart: best for long names",
    "heatmap": "Heatmap: best for spotting high and low values",
    "line": "Line chart: shows the trend across items",
    "bar": "Bar chart: best for one value per paper",
    "donut": "Donut chart: best for each paper's share of the total",
}
_ORDER = {
    SRC_METRICS: ("grouped_bar", "radar", "hbar", "heatmap", "line"),
    SRC_SIZE: ("bar", "hbar", "donut", "line"),
    SRC_SIMILARITY: ("heatmap", "grouped_bar", "hbar"),
}


def available_sources(has_metrics: bool, n_papers: int) -> List[str]:
    """Data sets that can be drawn, most useful first."""
    out = [SRC_METRICS] if has_metrics else []
    out += [SRC_SIZE]
    if n_papers >= 2:
        out.append(SRC_SIMILARITY)
    return out


def chart_types(source: str, radar_ok: bool = False) -> List[tuple]:
    """(id, label) pairs from most to least preferred for this data. The first one is the default.
    A radar chart needs 3 or more metrics that every paper reports, so it is left out otherwise."""
    ids = [t for t in _ORDER.get(source, ()) if t != "radar" or radar_ok]
    labels = [(t, _TYPE_LABELS[t]) for t in ids]
    if labels:
        labels[0] = (labels[0][0], labels[0][1] + " (recommended)")
    return labels
