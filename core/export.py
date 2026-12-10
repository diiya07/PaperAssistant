"""PDF export (reportlab). All paper-derived text is escaped and made font-safe.

SECURITY: reportlab Paragraphs parse XML-like markup, including <img src=...>
which can read local files. Therefore EVERY untrusted string goes through
esc() before it touches a Paragraph. Only tags we write ourselves (<b>) are raw.
"""
from __future__ import annotations

import contextvars
import csv
import io
import re
import unicodedata
from datetime import date
from typing import List, Sequence
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from core import cjk
from core.compare import Comparison, similarity_band
from core.config import ALMOND_CREAM, JET_BLACK, KHAKI_BEIGE, STONE_BROWN
from core.pipeline import PaperAnalysis
from core.paper_name import paper_title
from core.sections import SECTION_LABELS
from core.cite import apa, bibtex
from core.brief import build_brief
from core.polish import tidy
from core.citations import format_citation, normalize_style
from core.section_summaries import CORE_ORDER, DISPLAY_ORDER, label as section_label
from core.security import md_safe, strip_control_chars

_JET, _STONE, _KHAKI, _CREAM = (colors.HexColor(c) for c in ("#3368A0", "#4A6683", "#C8DFDB", "#F2EFE7"))   # blue & cream report palette

_REPLACE = {
    "\u2212": "-", "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2265": ">=", "\u2264": "<=",
    "\u2192": "->", "\u2190": "<-", "\u2248": "~", "\u2260": "!=", "\u00a0": " ", "\u200b": "",
    "\u2009": " ", "\u202f": " ", "\u2217": "*", "\u221a": "sqrt", "\u221e": "infinity",
}


# Chinese / Japanese reports embed a TrueType font found on this computer (core/pdf_fonts.py).
_CJK_FONT: contextvars.ContextVar = contextvars.ContextVar("pdf_cjk_font", default=None)       # per request, thread-safe
_CJK_MISSING: contextvars.ContextVar = contextvars.ContextVar("pdf_cjk_missing", default=False)


def _is_cjk_glyph(ch: str) -> bool:
    return bool(cjk._CJK.match(ch)) or "\u3000" <= ch <= "\u303f" or "\uff00" <= ch <= "\uffef"


def pdf_safe(text: str) -> str:
    """Make text renderable with the active font: Helvetica (cp1252 only) or, for Chinese/Japanese reports, a CID font.

    Greek letters become their names (alpha, beta); other unsupported characters become '?'.
    """
    out = []
    mode = _CJK_FONT.get()
    for ch in strip_control_chars(text or ""):
        if mode and _is_cjk_glyph(ch):
            out.append(ch)
            continue
        if ch in _REPLACE:
            out.append(_REPLACE[ch])
            continue
        try:
            ch.encode("cp1252")
            out.append(ch)
        except UnicodeEncodeError:
            name = unicodedata.name(ch, "")
            if name.startswith("GREEK") and "LETTER" in name:
                out.append(name.split("LETTER ")[-1].lower())
            else:
                out.append("?")
    return "".join(out)


def esc(text: str) -> str:
    return escape(pdf_safe(text))


def clip(text: str, limit: int) -> str:
    """Bound text length so one pathological value can never exceed a page."""
    text = text or ""
    return text if len(text) <= limit else text[: limit - 1] + "\u2026"


CELL_LIMIT = 300
PARA_LIMIT = 8000     # paragraphs split across pages safely; only table cells need a tight cap
ITEM_LIMIT = 1500


# ------------------------------------------------------------------ styles
def _styles(regular: str = "Helvetica", bold: str = "Helvetica-Bold"):
    base = dict(fontName=regular, textColor=colors.HexColor("#17304A"), alignment=TA_LEFT)
    return {
        "title": ParagraphStyle("title", fontName=bold, fontSize=18, leading=22,
                                textColor=_JET, spaceAfter=4),
        "meta": ParagraphStyle("meta", fontSize=8.5, leading=11, textColor=_STONE, spaceAfter=8, **{
            k: v for k, v in base.items() if k not in ("textColor",)}),
        "h2": ParagraphStyle("h2", fontName=bold, fontSize=12.5, leading=16, textColor=_JET,
                             spaceBefore=12, spaceAfter=4),
        "h3": ParagraphStyle("h3", fontName=bold, fontSize=10.5, leading=14, textColor=_STONE,
                             spaceBefore=6, spaceAfter=2),
        "body": ParagraphStyle("body", fontSize=10, leading=14.5, spaceAfter=4, **base),
        "bullet": ParagraphStyle("bullet", fontSize=10, leading=14, leftIndent=14, bulletIndent=3,
                                 spaceAfter=2, **base),
        "cell": ParagraphStyle("cell", fontSize=8.5, leading=11, wordWrap="CJK", **base),
        "cellh": ParagraphStyle("cellh", fontName=bold, fontSize=8.5, leading=11,
                                textColor=colors.white, wordWrap="CJK"),
        "note": ParagraphStyle("note", fontSize=8, leading=11, textColor=_STONE, spaceBefore=4,
                               **{k: v for k, v in base.items() if k != "textColor"}),
    }


S = _styles()
_CJK_STYLES: dict = {}


def _S():
    """Paragraph styles for the report being built (Helvetica, or the embedded CJK font for Chinese/Japanese)."""
    face = _CJK_FONT.get()
    if not face:
        return S
    if face not in _CJK_STYLES:
        _CJK_STYLES[face] = _styles(face, face)
    return _CJK_STYLES[face]


def _p(text: str, style: str = "body") -> Paragraph:
    return Paragraph(esc(clip(text, PARA_LIMIT)), _S()[style])


def _labeled(label: str, value: str) -> Paragraph:
    return Paragraph(f"<b>{esc(label)}:</b> {esc(clip(value, ITEM_LIMIT))}", _S()["body"])


def _bullets(items: Sequence[str]) -> List[Paragraph]:
    return [Paragraph(esc(clip(i, ITEM_LIMIT)), _S()["bullet"], bulletText="\u2022") for i in items]


def _table(rows: List[List[str]], widths: Sequence[float], header: bool = True, cell_limit: int = CELL_LIMIT) -> Table:
    data = []
    for r, row in enumerate(rows):
        style = "cellh" if header and r == 0 else "cell"
        data.append([Paragraph(esc(clip(str(c), cell_limit)), _S()[style]) for c in row])
    t = Table(data, colWidths=list(widths), repeatRows=1 if header else 0, splitByRow=1)
    cmds = [("GRID", (0, 0), (-1, -1), 0.4, _STONE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        cmds.append(("BACKGROUND", (0, 0), (-1, 0), _JET))
    cmds.append(("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, colors.HexColor("#F2EFE7")]))
    t.setStyle(TableStyle(cmds))
    return t


def _footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(_STONE)
    canvas.drawString(18 * mm, 10 * mm, "Generated by Paper Assistant. Extractive summaries: verify against the original paper.")
    canvas.drawRightString(doc.pagesize[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def _render(story: list, title: str, landscape_page: bool = False, show_footer: bool = True) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=(A4[1], A4[0]) if landscape_page else A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=18 * mm,
                            title=pdf_safe(title)[:120], author="Paper Assistant")
    hooks = {"onFirstPage": _footer, "onLaterPages": _footer} if show_footer else {}
    doc.build(story, **hooks)
    return buf.getvalue()


def build_selected_pdf(entries: Sequence[dict]) -> bytes:
    """Build a PDF containing only the explicitly selected paper names and content blocks.

    Each entry is {"title": str, "sections": [{"heading": str, "body": str | list[str]}]}.
    There is no cover page, date, app footer, or unselected report content.
    """
    def build() -> bytes:
        story = []
        for entry in entries:
            title = str(entry.get("title") or "")
            if title:
                story.append(_p(title, "title"))
            for part in entry.get("sections", []):
                heading = str(part.get("heading") or "")
                body = part.get("body", "")
                if heading:
                    story.append(_p(heading, "h2"))
                if isinstance(body, (list, tuple)):
                    for item in body:
                        story.extend(_selected_paragraphs(str(item), bullet=True))
                elif str(body).strip():
                    story.extend(_selected_paragraphs(str(body)))
        if not story:
            raise ValueError("Select at least one paper and one content section.")
        return _render(story, "Selected paper content", show_footer=False)

    fragments = []
    for entry in entries:
        fragments.append(str(entry.get("title") or ""))
        for part in entry.get("sections", []):
            fragments.append(str(part.get("heading") or ""))
            body = part.get("body", "")
            if isinstance(body, (list, tuple)):
                fragments.extend(str(item) for item in body)
            else:
                fragments.append(str(body))
    text = " ".join(fragments)
    return _with_cjk_font(text, build)


def _selected_paragraphs(text: str, bullet: bool = False) -> list:
    """Render all selected text without the short-field clipping used by compact report tables."""
    chunks = []
    for paragraph in (line for line in str(text).split("\n") if line.strip()):
        remaining = paragraph.strip()
        while remaining:
            if len(remaining) <= PARA_LIMIT - 100:
                chunks.append(remaining)
                break
            cut = remaining.rfind(" ", 0, PARA_LIMIT - 100)
            if cut < PARA_LIMIT // 2:
                cut = PARA_LIMIT - 100
            chunks.append(remaining[:cut])
            remaining = remaining[cut:].lstrip()
    out = []
    for index, chunk in enumerate(chunks):
        if bullet and index == 0:
            out.append(Paragraph(esc(chunk), _S()["bullet"], bulletText="\u2022"))
        elif bullet:
            out.append(Paragraph(esc(chunk), _S()["bullet"]))
        else:
            out.append(_p(chunk, "body"))
    return out


# ------------------------------------------------------------------ reports
def _build_paper_report_impl(a: PaperAnalysis, summary_len: int, citation_info=None, citation_style=None,
                             citation_extra=None) -> bytes:
    ki, story = a.key_info, []
    title = paper_title(a)
    story += [_p(title, "title")]
    facts = [f"File: {a.name}", f"{a.word_count:,} words"]
    if a.pages:
        facts.append(f"{a.pages} pages")
    facts.append(date.today().isoformat())
    story += [_p("  |  ".join(facts), "meta")]
    if _CJK_MISSING.get():
        story += [_p("Note: this paper is in Chinese or Japanese, but no CJK font was found on this computer, so those "
                     "characters appear as '?'. The Word reports are not affected. To fix the PDF, install "
                     "a CJK font or set PDF_CJK_FONT to a .ttf/.ttc file.", "note")]

    summary = tidy(a.summaries.get(summary_len, ""))
    story += [_p(f"Summary (about {summary_len} words)", "h2"), _p(summary or "Not enough readable text to summarize.")]
    brief = build_brief(a)
    if brief.takeaways:
        story += [_p("Key takeaways", "h2")] + _bullets([f"{t.label}: {t.text}" for t in brief.takeaways])
    if brief.numbers:
        story += [_p("By the numbers: " + "; ".join(f"{n} {v}" for n, v in brief.numbers))]
    if a.contributions:
        story += [_p("Contributions stated by the authors", "h2")] + _bullets([c.text for c in a.contributions])

    story += [_p("Key information", "h2")]
    rows = [["Field", "Value"],
            ["Title", ki.title or "Not detected"],
            ["Authors (verify)", ", ".join(ki.authors) or "Not detected"],
            ["Year", str(ki.year) if ki.year else "Not detected"],
            ["Study type", ki.study_type or "Not detected"],
            ["Sample", ki.sample or "Not detected"],
            ["Datasets", ", ".join(ki.datasets) or "None found"],
            ["Models / algorithms", ", ".join(ki.models) or "None found"],
            ["Metrics", ", ".join(ki.metrics) or "None found"],
            ["Reported values", "; ".join(f"{n} {v}" for n, v in ki.metric_values) or "None found"]]
    story += [_table(rows, [38 * mm, 136 * mm]), Spacer(1, 6)]
    if ki.problem:
        story += [_p("Research problem", "h3"), _p(ki.problem)]
    if ki.findings:
        story += [_p("Key findings", "h3")] + _bullets(ki.findings)

    if a.has_sections:
        story += [_p("Section-wise summaries", "h2")]
        for canon in DISPLAY_ORDER:
            text = a.section_summaries.get(canon)
            if text or canon in CORE_ORDER:
                story += [_p(section_label(canon), "h3"), _p(text or "Not identified in this paper.")]

    if a.quality:
        story += [_p("Structure checklist", "h2")]
        story += _bullets([f"{'Found' if q.found else 'Not found'}: {q.label}. {q.detail}" for q in a.quality])

    story += [_p("Research gaps (as stated by the authors)", "h2")]
    if a.gaps.source == "none":
        story += [_p("No limitations or future-work statements were found.")]
    else:
        story += [_p("Limitations", "h3")] + (_bullets(a.gaps.limitations) or [_p("None found.")])
        story += [_p("Future work", "h3")] + (_bullets(a.gaps.future_work) or [_p("None found.")])
    if a.gap_hints:
        story += [_p("Possible gaps to check (rule-based)", "h2"),
                  _p("Absence and size checks on the extracted text. They are prompts to look, not findings.", "note")]
        story += _bullets([f"{h.text} ({h.evidence})" for h in a.gap_hints])
    style = normalize_style(citation_style)
    story += [_p(f"Citation ({style}; detected automatically, verify before use)", "h2")]
    story += [_p(line, "body") for line in format_citation(citation_info or ki, a.name, style, citation_extra).split("\n")]
    return _render(story, title)


def build_comparison_report(c: Comparison, matrix=None) -> bytes:
    n, story = len(c.labels), []
    landscape = n >= 3 or matrix is not None
    usable = (297 - 36) * mm if landscape else 174 * mm
    story += [_p("Paper comparison", "title"), _p(f"{n} papers  |  {date.today().isoformat()}", "meta")]
    story += [_table([["Research paper", "File"]] + [[l, nm] for l, nm in zip(c.labels, c.names)],
                     [usable * 0.58, usable * 0.42])]

    if matrix is not None and matrix.rows:
        story += [_p("Paper comparison table", "h2")]
        weights = matrix.weights() if hasattr(matrix, "weights") else [1] * len(matrix.columns)
        total = float(sum(weights))
        widths = [usable * w / total for w in weights]
        story += [_table([list(matrix.columns)] + [list(r) for r in matrix.rows], widths, cell_limit=160)]

    def _chunks(seq, size=4):
        return [seq[k:k + size] for k in range(0, len(seq), size)]

    story += [_p("Similarity matrix", "h2")]
    for group in _chunks(list(range(n)), 5):
        cols = [c.labels[idx] for idx in group]
        first_w = min(56 * mm, usable * 0.34)
        w = (usable - first_w) / len(group)
        story += [_table([["Paper"] + cols] +
                         [[c.labels[i]] + [f"{c.similarity[i][j]:.0%}" for j in group] for i in range(n)],
                         [first_w] + [w] * len(group)), Spacer(1, 4)]
    i, j, v = c.most_similar
    story += [_p(f"Closest pair: {c.labels[i]} & {c.labels[j]} ({v:.0%}, {similarity_band(v)}). "
                 "Measures shared vocabulary, not agreement.", "note")]

    story += [_p("Side-by-side overview", "h2")]
    for group in _chunks(c.labels, 4):
        aspect_w = 38 * mm
        w = (usable - aspect_w) / len(group)
        story += [_table([["Aspect"] + group] + [[r["Aspect"]] + [r[l] for l in group] for r in c.overview],
                         [aspect_w] + [w] * len(group), cell_limit=180), Spacer(1, 4)]

    story += [_p("Research problem, findings & limitations per paper", "h2")]
    for lab, d in zip(c.labels, c.details):
        story += [_p(lab, "h3")]
        has_any = False
        if d.get("problem"):
            story += [_labeled("Problem", str(d["problem"]))]
            has_any = True
        if d.get("findings"):
            story += [_p("Key findings:")] + _bullets([str(x) for x in d["findings"]])
            has_any = True
        if d.get("limitations"):
            story += [_p("Stated limitations:")] + _bullets([str(x) for x in d["limitations"]])
            has_any = True
        if not has_any:
            story += [_p("Nothing detected.", "note")]

    if c.key_differences:
        story += [_p("Key differences at a glance", "h2")] + _bullets(c.key_differences)

    story += [_p("Commonalities", "h2")]
    lines = []
    for aspect, ov in c.overlap.items():
        if ov.shared_all:
            lines.append(f"{aspect} shared by all: {', '.join(ov.shared_all)}")
        lines += [f"{aspect} shared by {', '.join(c.labels[k] for k in owners)}: {item}" for item, owners in ov.partial]
    if c.shared_terms:
        lines.append("Common themes: " + ", ".join(c.shared_terms))
    story += _bullets(lines or ["No shared datasets, models, metrics or themes were detected."])

    story += [_p("Differences", "h2")]
    diff = []
    for k, lab in enumerate(c.labels):
        parts = [f"{a}: {', '.join(ov.unique[k])}" for a, ov in c.overlap.items() if ov.unique[k]]
        if c.distinct_terms[k]:
            parts.append("Distinctive themes: " + ", ".join(c.distinct_terms[k]))
        diff.append(f"{lab}: " + (" | ".join(parts) if parts else "No distinguishing features detected"))
    story += _bullets(diff)

    story += [_p("Reported metric values", "h2")]
    if c.metric_rows:
        for group in _chunks(c.labels, 4):
            metric_w = 40 * mm
            w = (usable - metric_w) / len(group)
            story += [_table([["Metric"] + group] + [[r["Metric"]] + [r[l] for l in group] for r in c.metric_rows],
                             [metric_w] + [w] * len(group)), Spacer(1, 4)]
        if c.metric_notes:
            story += [_p("Exact gaps", "h3")] + _bullets(c.metric_notes)
    else:
        story += [_p("No numeric metric values were detected.")]

    story += [_p("Possible research opportunities", "h2")]
    story += _bullets(c.opportunities or ["No automatic suggestions for this selection."])
    if c.future_work:
        story += [_p("Future work stated by the authors", "h3")]
        story += _bullets([f"{c.labels[i]}: {s}" for i, s in c.future_work])
    return _render(story, "Paper comparison", landscape_page=landscape)


# ------------------------------------------------------------------ PDF for notes, Q&A, cards, citations and the matrix
def _with_cjk_font(sample: str, build) -> bytes:
    """Chinese / Japanese text embeds a TrueType font when one is installed; everything else is unchanged."""
    from core import pdf_fonts
    lang = cjk.language((sample or "")[: cjk.SAMPLE_CHARS])
    face = pdf_fonts.font_name(lang) if lang in ("zh", "ja") else None
    token = _CJK_FONT.set(face)
    try:
        return build()
    finally:
        _CJK_FONT.reset(token)


def build_notes_pdf(entries: Sequence[dict]) -> bytes:
    """entries: dicts with title, file, status, authors, year, notes (plain text from the session)."""
    def build() -> bytes:
        story = [_p("Research notes", "title"), _p(f"{date.today().isoformat()}  |  {len(entries)} paper(s)", "meta")]
        for e in entries:
            story += [_p(e.get("title") or e.get("file") or "Paper", "h2")]
            facts = [f"File: {e.get('file', '')}", f"Status: {e.get('status', 'Unread')}"]
            if e.get("authors"):
                facts.append(f"Authors: {e['authors']}")
            if e.get("year"):
                facts.append(f"Year: {e['year']}")
            story += [_p("  |  ".join(facts), "meta"), _p((e.get("notes") or "").strip() or "No notes recorded yet.")]
        return _render(story, "Research notes")
    return _with_cjk_font(" ".join(str(e.get("notes", "")) for e in entries), build)


def build_qa_pdf(paper_name: str, history) -> bytes:
    """history: newest first, QAEntry-like objects (question, answer, sources, legend). Output is oldest first."""
    entries = list(history)[::-1]

    def build() -> bytes:
        story = [_p(f"Q&A history: {paper_name}", "title"), _p(f"{date.today().isoformat()}  |  {len(entries)} question(s)", "meta"),
                 _p("Answers were written by an AI model from short excerpts of the paper. They can be wrong. "
                    "Check them against the original paper.", "note")]
        for n, e in enumerate(entries, 1):
            story += [_p(f"{n}. {e.question}", "h2"), _p(e.answer)]
            if getattr(e, "legend", ""):
                story += [_p(f"Papers: {e.legend}", "note")]
            if e.sources:
                story += [_p("Excerpts used", "h3")] + _bullets([f"Excerpt {s.number}, {s.section}: {s.text[:700]}" for s in e.sources])
        return _render(story, f"Q&A history: {paper_name}")
    return _with_cjk_font(" ".join(e.answer for e in entries), build)


def build_text_pdf(title: str, blocks: Sequence[str]) -> bytes:
    """A simple PDF of text blocks (a citation or a bibliography)."""
    def build() -> bytes:
        story = [_p(title, "title"), _p(date.today().isoformat(), "meta")]
        for b in blocks:
            for line in (b or "").split("\n"):
                if line.strip():
                    story.append(_p(line))
        return _render(story, title)
    return _with_cjk_font(" ".join(blocks), build)


def build_card_pdf(a: PaperAnalysis, card) -> bytes:
    """card: core.summary_card.SummaryCard (title, rows of label / text / found)."""
    def build() -> bytes:
        story = [_p(card.title, "title"), _p(a.name, "meta")]
        for r in card.rows:
            story += [_p(r.label, "h3"), _p(r.text, "body" if r.found else "note")]
        story += [_p("Every line is copied from the paper's own text or detected values. Check it against the paper.", "note")]
        return _render(story, card.title)
    return _with_cjk_font(" ".join(r.text for r in card.rows), build)


def build_matrix_pdf(m) -> bytes:
    """m: core.lit_matrix.Matrix (columns, rows). Landscape so the wide table stays readable."""
    def build() -> bytes:
        usable = (297 - 36) * mm
        weights = m.weights() if hasattr(m, "weights") else [1] * len(m.columns)
        total = float(sum(weights))
        widths = [usable * w / total for w in weights]
        story = [_p("Paper comparison table", "title"), _p(f"{len(m.rows)} paper(s)  |  {date.today().isoformat()}", "meta"),
                 _table([list(m.columns)] + [list(r) for r in m.rows], widths, cell_limit=160)]
        return _render(story, "Paper comparison table", landscape_page=True)
    return _with_cjk_font(" ".join(" ".join(map(str, r)) for r in m.rows), build)


# ------------------------------------------------------------------ Markdown report
def build_paper_markdown(a: PaperAnalysis, summary_len: int, citation_info=None, citation_style=None,
                         citation_extra=None) -> str:
    """Markdown report. Every paper-derived string is neutralised with md_safe (no links/images/HTML)."""
    ki, ins = a.key_info, a.insights
    out = [f"# {md_safe(paper_title(a))}", "",
           f"*File: {md_safe(a.name)} | {a.word_count:,} words | {date.today().isoformat()}*", ""]
    out += [f"## Summary (about {summary_len} words)", md_safe(a.summaries.get(summary_len, "")), ""]
    if a.contributions:
        out += ["## Contributions stated by the authors"] + [f"- {md_safe(c.text)}" for c in a.contributions] + [""]
    out += ["## Key information",
            f"- **Authors (verify):** {md_safe(', '.join(ki.authors)) or 'Not detected'}",
            f"- **Year:** {ki.year or 'Not detected'}",
            f"- **Study type:** {md_safe(ki.study_type or '') or 'Not detected'}",
            f"- **Sample:** {md_safe(ki.sample or '') or 'Not detected'}",
            f"- **Datasets:** {md_safe(', '.join(ki.datasets)) or 'None found'}",
            f"- **Models / algorithms:** {md_safe(', '.join(ki.models)) or 'None found'}",
            f"- **Metrics:** {md_safe(', '.join(ki.metrics)) or 'None found'}",
            f"- **Reported values:** {md_safe('; '.join(f'{n} {v}' for n, v in ki.metric_values)) or 'None found'}", ""]
    if ki.problem:
        out += ["**Research problem:** " + md_safe(ki.problem), ""]
    if ki.findings:
        out += ["## Key findings"] + [f"- {md_safe(f)}" for f in ki.findings] + [""]
    if a.has_sections:
        out += ["## Section-wise summaries"]
        for canon in DISPLAY_ORDER:
            text = a.section_summaries.get(canon)
            if text or canon in CORE_ORDER:
                out += [f"### {section_label(canon)}", md_safe(text or "Not identified."), ""]
    if a.quality:
        out += ["## Structure checklist"] + [
            f"- {'Found' if q.found else 'Not found'}: {md_safe(q.label)}. {md_safe(q.detail)}" for q in a.quality] + [""]
    out += ["## Research gaps (as stated by the authors)"]
    if a.gaps.source == "none":
        out += ["No limitations or future-work statements were found.", ""]
    else:
        out += ["### Limitations"] + [f"- {md_safe(x)}" for x in a.gaps.limitations] + \
               ["### Future work"] + [f"- {md_safe(x)}" for x in a.gaps.future_work] + [""]
    if a.gap_hints:
        out += ["## Possible gaps to check (rule-based)",
                "*Absence and size checks on the extracted text. They are prompts to look, not findings.*"]
        out += [f"- {md_safe(h.text)} ({md_safe(h.evidence)})" for h in a.gap_hints] + [""]
    out += ["## Insights",
            f"- **Readability:** {ins.reading_ease:.0f}/100 ({md_safe(ins.reading_label)})"]
    if ins.keywords:
        out += ["- **Keywords:** " + md_safe(", ".join(k for k, _ in ins.keywords))]
    if ins.abbreviations:
        out += ["- **Abbreviations:** " + md_safe("; ".join(f"{x} = {y}" for x, y in ins.abbreviations))]
    cite_ki = citation_info or ki                      # user-corrected metadata when provided
    if citation_style is None:                         # old behaviour: APA plus BibTeX
        out += ["", "## Citation (detected automatically, verify before use)", "```", apa(cite_ki, a.name, citation_extra), "```",
                "```bibtex", bibtex(cite_ki, a.name, citation_extra), "```", ""]
    else:
        style = normalize_style(citation_style)
        fence = "```bibtex" if style == "BibTeX" else "```"
        out += ["", f"## Citation ({style}; detected automatically, verify before use)", fence,
                format_citation(cite_ki, a.name, style, citation_extra), "```", ""]
    return "\n".join(out)


# ------------------------------------------------------------------ CSV (spreadsheet-safe)
def csv_safe(value) -> str:
    """Stop spreadsheet formula injection: cells starting with = + - @ would be executed by Excel/Sheets."""
    s = re.sub(r"\s+", " ", strip_control_chars(str(value))).strip()[:500]
    return "'" + s if s[:1] in ("=", "+", "-", "@") else s


def build_comparison_csv(c: Comparison) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(["Overview"])
    w.writerow(["Aspect"] + c.labels)
    for r in c.overview:
        w.writerow([csv_safe(r["Aspect"])] + [csv_safe(r[l]) for l in c.labels])
    w.writerow([])
    w.writerow(["Reported metric values"])
    w.writerow(["Metric"] + c.labels)
    for r in c.metric_rows:
        w.writerow([csv_safe(r["Metric"])] + [csv_safe(r[l]) for l in c.labels])
    w.writerow([])
    w.writerow(["Similarity"])
    w.writerow([""] + c.labels)
    for i, lab in enumerate(c.labels):
        w.writerow([lab] + [f"{c.similarity[i][j]:.2f}" for j in range(len(c.labels))])
    w.writerow([])
    w.writerow(["Files"])
    for lab, name in zip(c.labels, c.names):
        w.writerow([lab, csv_safe(name)])
    return "\ufeff" + buf.getvalue()          # BOM so Excel opens UTF-8 correctly


def build_paper_report(a: PaperAnalysis, summary_len: int, citation_info=None, citation_style=None,
                       citation_extra=None) -> bytes:
    """PDF report. Chinese and Japanese papers embed a CJK font when one is installed; everything else is unchanged."""
    from core import pdf_fonts
    lang = cjk.language((a.text or "")[:cjk.SAMPLE_CHARS])
    face = pdf_fonts.font_name(lang) if lang in ("zh", "ja") else None
    t1, t2 = _CJK_FONT.set(face), _CJK_MISSING.set(lang in ("zh", "ja") and face is None)
    try:
        return _build_paper_report_impl(a, summary_len, citation_info, citation_style, citation_extra)
    finally:
        _CJK_FONT.reset(t1)
        _CJK_MISSING.reset(t2)
