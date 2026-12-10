"""Excel (.xlsx) export of a paper comparison (openpyxl). Every cell is stored as text, never as a formula."""
from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from core.compare import Comparison
from core.export_docx import clean

CELL = 400


def _sheet(wb: Workbook, title: str, rows, widths):
    ws = wb.create_sheet(title)
    for r in rows:
        ws.append([clean(c, CELL) for c in r])
    head = PatternFill("solid", fgColor="3368A0")
    for cell in ws[1]:
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), head
    for row in ws.iter_rows():
        for cell in row:
            cell.data_type = "s"
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    ws.freeze_panes = "B2"
    return ws


def build_comparison_xlsx(c: Comparison) -> bytes:
    wb = Workbook()
    wb.remove(wb.active)
    n = len(c.labels)
    wide = [26] + [34] * n
    _sheet(wb, "Overview", [["Aspect"] + c.labels] + [[r["Aspect"]] + [r[l] for l in c.labels] for r in c.overview], wide)
    _sheet(wb, "Metrics", [["Metric"] + c.labels] + [[r["Metric"]] + [r[l] for l in c.labels] for r in c.metric_rows], wide)
    if c.key_differences or c.metric_notes:
        _sheet(wb, "Key differences", [["Type", "Note"]] + [["Difference", t] for t in c.key_differences]
               + [["Metric gap", t] for t in c.metric_notes], [16, 120])
    _sheet(wb, "Similarity", [[""] + c.labels] + [[lab] + [f"{c.similarity[i][j]:.2f}" for j in range(n)]
                                                   for i, lab in enumerate(c.labels)], [14] + [14] * n)
    _sheet(wb, "Files", [["Research paper", "File"]] + [[l, nm] for l, nm in zip(c.labels, c.names)], [42, 60])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
