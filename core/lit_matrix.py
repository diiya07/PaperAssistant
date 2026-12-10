"""Literature matrix: one row per loaded paper, one column per aspect, for Excel or CSV.

Values are the ones the analysis already detected (names, values, sentences from the paper). The Excel file stores EVERY
cell as plain text, so a value that starts with = + - @ can never run as a formula, and control characters that Excel
cannot store are removed. The CSV is formula-safe in the same way as the other CSV exports.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from typing import List, Sequence

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from core.compare import _metric_key
from core.paper_name import paper_title
from core.export import csv_safe
from core.export_docx import clean
from core.pipeline import PaperAnalysis

# Every column the table can have. Which ones appear depends on the selected papers (see build_matrix).
COLUMNS = ["Paper", "File", "Year", "Study type", "Sample", "Datasets", "Models", "Metrics", "Other reported values",
           "Main finding", "First stated limitation", "Main contribution"]
MAX_PAPERS = 50
CELL_CHARS = 600
MAX_METRIC_COLUMNS = 6          # one column per reported metric (Accuracy, F1, p-value ...), most widely reported first

# Relative PDF width and Excel width (characters) per column. Metric columns are not listed: they use the default.
_PDF_WEIGHT = {"Paper": 26, "File": 22, "Year": 10, "Study type": 18, "Sample": 18, "Datasets": 22, "Models": 22,
               "Metrics": 20, "Other reported values": 26, "Main finding": 30, "First stated limitation": 30,
               "Main contribution": 30}
_XLSX_WIDTH = {"Paper": 30, "File": 24, "Year": 7, "Study type": 16, "Sample": 18, "Datasets": 24, "Models": 24,
               "Metrics": 22, "Other reported values": 32, "Main finding": 48, "First stated limitation": 48,
               "Main contribution": 48}


@dataclass(frozen=True)
class Matrix:
    columns: List[str]
    rows: List[List[str]]

    def weights(self) -> List[int]:
        return [_PDF_WEIGHT.get(c, 14) for c in self.columns]

    def widths(self) -> List[int]:
        return [_XLSX_WIDTH.get(c, 16) for c in self.columns]


def _cell(text) -> str:
    t = " ".join(str(text if text is not None else "").split())
    return t if len(t) <= CELL_CHARS else t[: CELL_CHARS - 1].rstrip() + "\u2026"


def _metric_columns(analyses: Sequence[PaperAnalysis], reserved: set) -> List[tuple]:
    """(header, key) for the metrics these papers actually report. Ranked by how many papers report them."""
    display: dict = {}
    count: dict = {}
    for a in analyses:
        seen = set()
        for name, _ in a.key_info.metric_values:
            k = _metric_key(name)
            display.setdefault(k, name)
            if k not in seen:
                seen.add(k)
                count[k] = count.get(k, 0) + 1
    order = {k: i for i, k in enumerate(display)}
    keys = sorted(count, key=lambda k: (-count[k], order[k]))[:MAX_METRIC_COLUMNS]
    out, used = [], {c.lower() for c in reserved}
    for k in keys:
        head = display[k]
        head = head[:1].upper() + head[1:] if head.islower() else head
        if head.lower() in used:
            head = f"{head} (value)"
        used.add(head.lower())
        out.append((head, k))
    return out


def build_matrix(analyses: Sequence[PaperAnalysis]) -> Matrix:
    """The columns depend on the papers: descriptive columns appear only when at least one selected paper has a value,
    and each metric the papers report (Accuracy, F1, p-value, hazard ratio ...) gets its own column holding that
    paper's exact value(s). Metrics outside the top columns are listed under "Other reported values"."""
    papers = list(analyses)[:MAX_PAPERS]
    if not papers:
        return Matrix(list(COLUMNS), [])
    desc = []
    metric_cols = _metric_columns(papers, set(COLUMNS))
    shown_keys = {k for _, k in metric_cols}
    for a in papers:
        ki = a.key_info
        extra = [f"{n} {v}" for n, v in ki.metric_values if _metric_key(n) not in shown_keys]
        by_key: dict = {}
        for n, v in ki.metric_values:
            vals = by_key.setdefault(_metric_key(n), [])
            if v not in vals:
                vals.append(v)
        desc.append({
            "Paper": paper_title(a), "File": a.name, "Year": ki.year or "",
            "Study type": ki.study_type or "", "Sample": ki.sample or "", "Datasets": ", ".join(ki.datasets),
            "Models": ", ".join(ki.models), "Metrics": ", ".join(ki.metrics),
            "Other reported values": "; ".join(extra),
            "Main finding": ki.findings[0] if ki.findings else "",
            "First stated limitation": a.gaps.limitations[0] if a.gaps.limitations else "",
            "Main contribution": a.contributions[0].text if a.contributions else "",
            **{head: " / ".join(by_key.get(k, [])) for head, k in metric_cols},
        })
    fixed_before = [c for c in COLUMNS[:8]]
    fixed_after = [c for c in COLUMNS[8:]]
    present = lambda c: c in ("Paper", "File") or any(str(d[c]).strip() for d in desc)
    columns = ([c for c in fixed_before if present(c)] + [h for h, _ in metric_cols]
               + [c for c in fixed_after if present(c)])
    rows = [[_cell(d[c]) for c in columns] for d in desc]
    return Matrix(columns, rows)


def matrix_to_csv(m: Matrix) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(m.columns)
    for r in m.rows:
        w.writerow([csv_safe(c) for c in r])
    return buf.getvalue()


def matrix_to_xlsx(m: Matrix) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Paper comparison"
    ws.append([clean(c, 80) for c in m.columns])
    for r in m.rows:
        ws.append([clean(c, CELL_CHARS) for c in r])
    head = PatternFill("solid", fgColor="3368A0")
    for cell in ws[1]:
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), head
    for row in ws.iter_rows():
        for cell in row:
            cell.data_type = "s"                                  # text, never a formula, whatever it starts with
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    for idx, width in enumerate(m.widths(), start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width
    ws.freeze_panes = "C2"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
