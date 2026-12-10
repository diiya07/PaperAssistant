"""Download of the Q&A history as Markdown. Every piece of text goes through md_safe (no links, images or HTML)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable, List

from core.qa_sources import Source
from core.security import md_safe

MAX_EXCERPT_CHARS = 1500


@dataclass(frozen=True)
class QAEntry:
    """One question and answer kept in the session (never written to disk)."""
    question: str
    answer: str
    sources: List[Source]
    legend: str = ""          # multi-paper answers: 'Paper 1 = a.pdf; Paper 2 = b.pdf'


def _badges(src) -> str:
    tags = []
    if src.cited:
        tags.append("cited in the answer")
    if src.closest:
        tags.append("closest wording match")
    return f" ({', '.join(tags)})" if tags else ""


def build_qa_markdown(paper_name: str, history: Iterable) -> str:
    """history: newest first, items are QAEntry-like objects (question, answer, sources). Output is oldest first."""
    entries = list(history)[::-1]
    out = [f"# Q&A history: {md_safe(paper_name)}", "",
           f"*{date.today().isoformat()} | {len(entries)} question(s)*", "",
           "> Answers were written by an AI model from short excerpts of the paper. They can be wrong. "
           "Check them against the original paper.", ""]
    if not entries:
        return "\n".join(out + ["No questions were asked yet.", ""])
    for n, e in enumerate(entries, 1):
        out += [f"## {n}. {md_safe(e.question)}", "", md_safe(e.answer), ""]
        if getattr(e, "legend", ""):
            out += [f"*Papers: {md_safe(e.legend)}*", ""]
        out += ["**Excerpts used**", ""]
        for s in e.sources:
            out += [f"- Excerpt {s.number}, {md_safe(s.section)}{_badges(s)}: {md_safe(s.text[:MAX_EXCERPT_CHARS])}"]
        out += [""]
    return "\n".join(out)
