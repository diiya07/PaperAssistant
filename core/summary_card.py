"""At-a-glance card: problem, method, data, results, limitations and contributions of ONE paper.

Everything on the card is copied from what the analysis already found in the paper (sentences, detected names and
values). Nothing is generated, so nothing can be invented. A row says "Not found" when the paper gave nothing for it.
"""
from __future__ import annotations

import io
from dataclasses import dataclass
from typing import List

from core.export_docx import _bullets, _h, _meta, _new_document, _para, _title, _to_bytes, clean
from core.pipeline import PaperAnalysis
from core.paper_name import paper_title
from core.preprocess import split_sentences
from core.security import md_safe

NOT_FOUND = "Not found in this paper."
MAX_CHARS = 450


@dataclass(frozen=True)
class CardRow:
    label: str
    text: str
    found: bool


@dataclass(frozen=True)
class SummaryCard:
    title: str
    rows: List[CardRow]


def _first_sentences(text: str, n: int = 2, limit: int = MAX_CHARS) -> str:
    out, size = [], 0
    for s in split_sentences(text or "")[:n]:
        if out and size + len(s) > limit:
            break
        out.append(s)
        size += len(s) + 1
    joined = " ".join(out)
    return joined if len(joined) <= limit else joined[: limit - 1].rstrip() + "\u2026"


def _clip(text: str, limit: int = MAX_CHARS) -> str:
    t = " ".join((text or "").split())
    return t if len(t) <= limit else t[: limit - 1].rstrip() + "\u2026"


def _names(items, n: int = 5, each: int = 60) -> str:
    return ", ".join(_clip(x, each) for x in items[:n])


def _row(label: str, parts: List[str]) -> CardRow:
    text = " ".join(p.strip() for p in parts if p and p.strip())
    return CardRow(label, text, True) if text else CardRow(label, NOT_FOUND, False)


def build_card(a: PaperAnalysis) -> SummaryCard:
    ki, s = a.key_info, a.section_summaries
    problem = ki.problem or (a.contributions[0].text if a.contributions else "") or _first_sentences(s.get("abstract") or "", 1)
    method = [_first_sentences(s.get("methodology") or "", 2)]
    if ki.models:
        method.append("Models: " + _names(ki.models) + ".")
    data = []
    if ki.datasets:
        data.append("Datasets: " + _names(ki.datasets) + ".")
    if ki.sample:
        data.append("Sample: " + _clip(ki.sample, 80) + ".")
    if ki.study_type:
        data.append("Study type: " + _clip(ki.study_type, 60) + ".")
    results = []
    if ki.metric_values:
        results.append("Reported: " + "; ".join(_clip(f"{n} {v}", 60) for n, v in ki.metric_values[:6]) + ".")
    results.append(_clip(ki.findings[0]) if ki.findings else _first_sentences(s.get("results") or "", 1))
    limits = [_clip(x) for x in a.gaps.limitations[:2]]
    contribs = [_clip(c.text) for c in a.contributions[:2]]
    return SummaryCard(_clip(paper_title(a), 200), [
        _row("Problem", [_first_sentences(problem, 1)]), _row("Method", method), _row("Data", data),
        _row("Results", results), _row("Limitations", limits), _row("Contributions", contribs)])


def card_to_markdown(a: PaperAnalysis, card: SummaryCard) -> str:
    out = [f"# {md_safe(card.title)}", "", f"*{md_safe(a.name)}*", ""]
    for r in card.rows:
        out += [f"**{r.label}.** {md_safe(r.text)}", ""]
    out.append("*Every line is copied from the paper's own text or detected values. Check it against the paper.*")
    return "\n".join(out) + "\n"


def card_to_docx(a: PaperAnalysis, card: SummaryCard) -> bytes:
    doc = _new_document(card.title)
    _title(doc, card.title)
    _meta(doc, a.name)
    for r in card.rows:
        _h(doc, r.label, 2)
        _para(doc, r.text, italic=not r.found)
    _para(doc, "Every line is copied from the paper's own text or detected values. Check it against the paper.", italic=True)
    return _to_bytes(doc)
