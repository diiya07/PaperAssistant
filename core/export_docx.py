"""Word (.docx) export for the paper report and the comparison (python-docx).

SECURITY: Word does not interpret markup inside run text, but python-docx raises on characters that are not valid
in XML, and unbounded text can make huge files. So every string passes through clean() (XML-safe characters only,
control characters removed, hard length cap) before it reaches the document. Nothing is fetched or executed, and
no hyperlinks, fields or images are created from paper text.
"""
from __future__ import annotations

import io
import re
from datetime import date
from typing import List, Optional, Sequence

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

from core.brief import build_brief
from core.polish import tidy
from core.citations import format_citation, normalize_style
from core.compare import Comparison, similarity_band
from core.pipeline import PaperAnalysis
from core.paper_name import paper_title
from core.section_summaries import CORE_ORDER, DISPLAY_ORDER, label as section_label
from core.security import strip_control_chars

PARA_LIMIT = 8000
ITEM_LIMIT = 1500
CELL_LIMIT = 300
_NOT_XML = re.compile("[^\u0009\u000a\u000d\u0020-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")
_NON_CHARS = re.compile("[\ufffe\uffff]")
_JET = RGBColor(0x17, 0x30, 0x4A)
_STONE = RGBColor(0x4A, 0x66, 0x83)


def clean(text, limit: int = PARA_LIMIT) -> str:
    """Text that is safe to put in a Word run: valid XML characters only, no control characters, bounded."""
    t = strip_control_chars(str(text if text is not None else ""))
    t = _NON_CHARS.sub("", _NOT_XML.sub("", t))
    t = t.replace("\u00a0", " ")
    return t if len(t) <= limit else t[: limit - 1] + "\u2026"


# ------------------------------------------------------------------ building blocks
def _new_document(title: str) -> Document:
    doc = Document()
    doc.core_properties.title = clean(title, 120)
    doc.core_properties.author = "Paper Assistant"
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    return doc


def _title(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    r = p.add_run(clean(text, 300))
    r.bold, r.font.size, r.font.color.rgb = True, Pt(20), _JET


def _meta(doc: Document, text: str) -> None:
    r = doc.add_paragraph().add_run(clean(text, 300))
    r.font.size, r.font.color.rgb = Pt(9), _STONE


def _h(doc: Document, text: str, level: int = 1) -> None:
    doc.add_heading(clean(text, 200), level=level)


def _para(doc: Document, text: str, italic: bool = False) -> None:
    p = doc.add_paragraph()
    r = p.add_run(clean(text, PARA_LIMIT))
    r.italic = italic


def _labeled(doc: Document, label: str, value: str) -> None:
    p = doc.add_paragraph()
    p.add_run(clean(label, 80) + ": ").bold = True
    p.add_run(clean(value, ITEM_LIMIT))


def _bullets(doc: Document, items: Sequence[str]) -> None:
    for i in items:
        doc.add_paragraph(clean(i, ITEM_LIMIT), style="List Bullet")


def _table(doc: Document, rows: List[List[str]]) -> None:
    ncols = max(len(r) for r in rows)
    t = doc.add_table(rows=len(rows), cols=ncols)
    t.style = "Table Grid"
    for r, row in enumerate(rows):
        for c in range(ncols):
            cell = t.cell(r, c)
            cell.text = ""
            run = cell.paragraphs[0].add_run(clean(row[c] if c < len(row) else "", CELL_LIMIT))
            run.font.size = Pt(9)
            run.bold = r == 0
    doc.add_paragraph()


def _to_bytes(doc: Document) -> bytes:
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ------------------------------------------------------------------ paper report
def build_paper_docx(a: PaperAnalysis, summary_len: int, citation_info=None, citation_style: Optional[str] = None,
                     citation_extra=None) -> bytes:
    ki, ins = a.key_info, a.insights
    title = paper_title(a)
    doc = _new_document(title)
    _title(doc, title)
    facts = [f"File: {a.name}", f"{a.word_count:,} words"]
    if a.pages:
        facts.append(f"{a.pages} pages")
    facts.append(date.today().isoformat())
    _meta(doc, "  |  ".join(facts))

    _h(doc, f"Summary (about {summary_len} words)", 1)
    _para(doc, tidy(a.summaries.get(summary_len, "")) or "Not enough readable text to summarize.")
    _para(doc, "Extractive summary: sentences are copied from the paper, with citation markers removed.", italic=True)

    brief = build_brief(a)
    if brief.takeaways:
        _h(doc, "Key takeaways", 1)
        _bullets(doc, [f"{t.label}: {t.text}" for t in brief.takeaways])
    if brief.numbers:
        _para(doc, "By the numbers: " + "; ".join(f"{n} {v}" for n, v in brief.numbers))

    if a.contributions:
        _h(doc, "Contributions stated by the authors", 1)
        _bullets(doc, [c.text for c in a.contributions])

    _h(doc, "Key information", 1)
    _table(doc, [["Field", "Value"],
                 ["Title", ki.title or "Not detected"],
                 ["Authors (verify)", ", ".join(ki.authors) or "Not detected"],
                 ["Year", str(ki.year) if ki.year else "Not detected"],
                 ["Study type", ki.study_type or "Not detected"],
                 ["Sample", ki.sample or "Not detected"],
                 ["Datasets", ", ".join(ki.datasets) or "None found"],
                 ["Models / algorithms", ", ".join(ki.models) or "None found"],
                 ["Metrics", ", ".join(ki.metrics) or "None found"],
                 ["Reported values", "; ".join(f"{n} {v}" for n, v in ki.metric_values) or "None found"]])
    if ki.problem:
        _h(doc, "Research problem", 2)
        _para(doc, ki.problem)
    if ki.findings:
        _h(doc, "Key findings", 2)
        _bullets(doc, ki.findings)

    if a.has_sections:
        _h(doc, "Section-wise summaries", 1)
        for canon in DISPLAY_ORDER:
            text = a.section_summaries.get(canon)
            if text or canon in CORE_ORDER:
                _h(doc, section_label(canon), 2)
                _para(doc, text or "Not identified in this paper.")

    if a.quality:
        _h(doc, "Structure checklist", 1)
        _bullets(doc, [f"{'Found' if q.found else 'Not found'}: {q.label}. {q.detail}" for q in a.quality])

    _h(doc, "Research gaps (as stated by the authors)", 1)
    if a.gaps.source == "none":
        _para(doc, "No limitations or future-work statements were found.")
    else:
        _h(doc, "Limitations", 2)
        _bullets(doc, a.gaps.limitations) if a.gaps.limitations else _para(doc, "None found.")
        _h(doc, "Future work", 2)
        _bullets(doc, a.gaps.future_work) if a.gaps.future_work else _para(doc, "None found.")
    if a.gap_hints:
        _h(doc, "Possible gaps to check (rule-based)", 1)
        _para(doc, "Absence and size checks on the extracted text. They are prompts to look, not findings.", italic=True)
        _bullets(doc, [f"{h.text} ({h.evidence})" for h in a.gap_hints])

    _h(doc, "Insights", 1)
    _labeled(doc, "Readability", f"{ins.reading_ease:.0f}/100 ({ins.reading_label})")
    if ins.keywords:
        _labeled(doc, "Keywords", ", ".join(k for k, _ in ins.keywords))
    if ins.abbreviations:
        _labeled(doc, "Abbreviations", "; ".join(f"{x} = {y}" for x, y in ins.abbreviations))

    style = normalize_style(citation_style)
    _h(doc, f"Citation ({style}; detected automatically, verify before use)", 1)
    cite = format_citation(citation_info or ki, a.name, style, citation_extra)
    for line in cite.split("\n"):
        p = doc.add_paragraph()
        p.add_run(clean(line, 600)).font.name = "Consolas"

    foot = doc.add_paragraph()
    run = foot.add_run("Generated by Paper Assistant. Extractive summaries: verify against the original paper.")
    run.font.size, run.font.color.rgb = Pt(8), _STONE
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return _to_bytes(doc)


# ------------------------------------------------------------------ comparison
def build_comparison_docx(c: Comparison) -> bytes:
    n = len(c.labels)
    doc = _new_document("Paper comparison")
    _title(doc, "Paper comparison")
    _meta(doc, f"{n} papers  |  {date.today().isoformat()}")
    _table(doc, [["Research paper", "File"]] + [[l, nm] for l, nm in zip(c.labels, c.names)])

    _h(doc, "Similarity", 1)
    _table(doc, [["Paper"] + c.labels] +
           [[c.labels[i]] + [f"{c.similarity[i][j]:.0%}" for j in range(n)] for i in range(n)])
    i, j, v = c.most_similar
    _para(doc, f"Most similar: {c.labels[i]} and {c.labels[j]} ({v:.0%}, {similarity_band(v)}). "
               "Based on shared vocabulary, not on agreement of results.", italic=True)

    _h(doc, "Side-by-side overview", 1)
    _table(doc, [["Aspect"] + c.labels] + [[r["Aspect"]] + [r[l] for l in c.labels] for r in c.overview])

    if c.key_differences:
        _h(doc, "Key differences at a glance", 1)
        _bullets(doc, c.key_differences)

    _h(doc, "Commonalities", 1)
    lines = []
    for aspect, ov in c.overlap.items():
        if ov.shared_all:
            lines.append(f"{aspect} shared by all: {', '.join(ov.shared_all)}")
        lines += [f"{aspect} shared by {', '.join(c.labels[k] for k in owners)}: {item}" for item, owners in ov.partial]
    if c.shared_terms:
        lines.append("Common themes: " + ", ".join(c.shared_terms))
    _bullets(doc, lines or ["No shared datasets, models, metrics or themes were detected."])

    _h(doc, "Differences", 1)
    diff = []
    for k, lab in enumerate(c.labels):
        parts = [f"{a}: {', '.join(ov.unique[k])}" for a, ov in c.overlap.items() if ov.unique[k]]
        if c.distinct_terms[k]:
            parts.append("distinctive themes: " + ", ".join(c.distinct_terms[k]))
        diff.append(f"{lab} - " + (" | ".join(parts) if parts else "no distinguishing features detected"))
    _bullets(doc, diff)

    _h(doc, "Reported metric values", 1)
    if c.metric_rows:
        _table(doc, [["Metric"] + c.labels] + [[r["Metric"]] + [r[l] for l in c.labels] for r in c.metric_rows])
        _para(doc, "Values are only directly comparable when papers use the same dataset and protocol.", italic=True)
        if c.metric_notes:
            _h(doc, "Exact gaps", 2)
            _bullets(doc, c.metric_notes)
    else:
        _para(doc, "No numeric metric values were detected.")

    _h(doc, "Possible research opportunities", 1)
    _para(doc, "Rule-based prompts generated from the differences above. Investigate before relying on them.",
          italic=True)
    _bullets(doc, c.opportunities or ["No automatic suggestions for this selection."])
    if c.future_work:
        _h(doc, "Future work stated by the authors", 2)
        _bullets(doc, [f"{c.labels[i]}: {s}" for i, s in c.future_work])
    return _to_bytes(doc)


# ------------------------------------------------------------------ notes, Q&A and citations as Word files
def build_notes_docx(entries: Sequence[dict]) -> bytes:
    """entries: dicts with title, file, status, authors, year, notes (all plain text from the session)."""
    doc = _new_document("Research notes")
    _title(doc, "Research notes")
    _meta(doc, f"{date.today().isoformat()}  |  {len(entries)} paper(s)")
    for e in entries:
        _h(doc, e.get("title") or e.get("file") or "Paper", 1)
        facts = [f"File: {e.get('file', '')}", f"Status: {e.get('status', 'Unread')}"]
        if e.get("authors"):
            facts.append(f"Authors: {e['authors']}")
        if e.get("year"):
            facts.append(f"Year: {e['year']}")
        _meta(doc, "  |  ".join(facts))
        note = (e.get("notes") or "").strip()
        _para(doc, note or "No notes recorded yet.", italic=not note)
    return _to_bytes(doc)


def build_qa_docx(paper_name: str, history) -> bytes:
    """history: newest first, QAEntry-like objects (question, answer, sources, legend). Output is oldest first."""
    entries = list(history)[::-1]
    doc = _new_document(f"Q&A history: {paper_name}")
    _title(doc, f"Q&A history: {paper_name}")
    _meta(doc, f"{date.today().isoformat()}  |  {len(entries)} question(s)")
    _para(doc, "Answers were written by an AI model from short excerpts of the paper. They can be wrong. "
               "Check them against the original paper.", italic=True)
    for n, e in enumerate(entries, 1):
        _h(doc, f"{n}. {e.question}", 2)
        _para(doc, e.answer)
        if getattr(e, "legend", ""):
            _para(doc, f"Papers: {e.legend}", italic=True)
        if e.sources:
            _labeled(doc, "Excerpts used", "")
            _bullets(doc, [f"Excerpt {s.number}, {s.section}: {s.text[:1000]}" for s in e.sources])
    return _to_bytes(doc)


def build_text_docx(title: str, blocks: Sequence[str]) -> bytes:
    """A simple Word file of text blocks (used for a citation or a bibliography)."""
    doc = _new_document(title)
    _title(doc, title)
    _meta(doc, date.today().isoformat())
    for b in blocks:
        _para(doc, b)
    return _to_bytes(doc)


def build_selected_docx(entries: Sequence[dict]) -> bytes:
    """Word version of build_selected_pdf: only the chosen papers and content blocks, no cover page or footer.

    Each entry is {"title": str, "sections": [{"heading": str, "body": str | list[str]}]}."""
    doc = _new_document("Selected paper content")
    wrote = False
    for n, entry in enumerate(entries):
        if n:
            doc.add_page_break()
        title = str(entry.get("title") or "")
        if title:
            _title(doc, title)
            wrote = True
        for part in entry.get("sections", []):
            heading, body = str(part.get("heading") or ""), part.get("body", "")
            if heading:
                _h(doc, heading, 1)
                wrote = True
            if isinstance(body, (list, tuple)):
                _bullets(doc, [str(x) for x in body if str(x).strip()])
            else:
                for para in re.split(r"\n\s*\n|\n", str(body)):
                    if para.strip():
                        _para(doc, para)
            wrote = wrote or bool(body)
    if not wrote:
        raise ValueError("Select at least one paper and one content section.")
    return _to_bytes(doc)
