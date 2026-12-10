"""Reading view: the paper's own text with the sentences chosen for the summary marked in context.

Sentences are split with the same splitter the summariser uses, so a sentence is marked when its exact text is part of
the summary. Nothing is rewritten; the text shown is the extracted text of the paper (headings, figures and tables
may be missing or out of order, depending on the file).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from core.pipeline import PaperAnalysis
from core.preprocess import split_sentences
from core.sections import SECTION_LABELS

MAX_CHARS = 60000
MAX_PARAGRAPHS = 400
PARAGRAPH_SENTENCES = 6
PARAGRAPH_CHARS = 1000
MIN_MARK_CHARS = 20                 # very short fragments are never marked (they could match by accident)

Parts = List[Tuple[str, bool]]


@dataclass(frozen=True)
class ReadingBlock:
    canon: str
    label: str
    paragraphs: List[Parts] = field(default_factory=list)


@dataclass(frozen=True)
class ReadingView:
    blocks: List[ReadingBlock]
    marked: int                     # displayed sentences that are part of the summary
    summary_sentences: int
    summary_found: int              # summary sentences located in the text
    truncated: bool                 # the display was cut at MAX_CHARS or MAX_PARAGRAPHS


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def sources_of(a: PaperAnalysis) -> List[Tuple[str, str]]:
    """(canonical section, text) pairs; a paper without recognised sections is one block."""
    if a.section_text:
        return list(a.section_text)
    return [("body", a.body_text or a.text)]


def sections_available(a: PaperAnalysis) -> List[Tuple[str, str]]:
    """(canon, label) in reading order, without repeats."""
    out, seen = [], set()
    for canon, body in sources_of(a):
        if canon not in seen and body.strip():
            seen.add(canon)
            out.append((canon, SECTION_LABELS.get(canon, "Text")))
    return out


def _spaced(parts: Parts) -> Parts:
    """Spaces belong to the unmarked parts only: Markdown cannot bold text that starts or ends with a space."""
    out: Parts = []
    for i, (t, hit) in enumerate(parts):
        if not hit:
            t = (" " if i > 0 else "") + t + (" " if i < len(parts) - 1 else "")
        out.append((t, hit))
    return out


def _paragraphs(sentences: Sequence[str], summary: str) -> Tuple[List[Parts], int]:
    paras: List[Parts] = []
    cur: Parts = []
    count, chars, marked = 0, 0, 0
    for s in sentences:
        hit = len(s) >= MIN_MARK_CHARS and s in summary
        marked += hit
        if cur and cur[-1][1] == hit:
            cur[-1] = (cur[-1][0] + " " + s, hit)
        else:
            cur.append((s, hit))
        count += 1
        chars += len(s) + 1
        if count >= PARAGRAPH_SENTENCES or chars >= PARAGRAPH_CHARS:
            paras.append(_spaced(cur))
            cur, count, chars = [], 0, 0
    if cur:
        paras.append(_spaced(cur))
    return paras, marked


def build_reading_view(a: PaperAnalysis, summary_text: str, only: Optional[str] = None,
                       max_chars: int = MAX_CHARS, max_paragraphs: int = MAX_PARAGRAPHS) -> ReadingView:
    summary = _norm(summary_text)
    wanted = [_norm(s) for s in split_sentences(summary)]
    blocks: List[ReadingBlock] = []
    all_text: List[str] = []
    marked = shown_chars = shown_paras = 0
    truncated = False
    for canon, body in sources_of(a):
        sents = split_sentences(body)
        all_text.append(" ".join(sents))
        if only is not None and canon != only:
            continue
        if truncated or not sents:
            continue
        paras, _ = _paragraphs(sents, summary)
        kept: List[Parts] = []
        for p in paras:
            size = sum(len(t) for t, _ in p)
            if shown_chars + size > max_chars or shown_paras >= max_paragraphs:
                truncated = True
                break
            kept.append(p)
            shown_chars += size
            shown_paras += 1
            marked += sum(len(split_sentences(t)) for t, hit in p if hit)
        if kept:
            blocks.append(ReadingBlock(canon, SECTION_LABELS.get(canon, "Text"), kept))
    haystack = " ".join(all_text)
    found = sum(1 for s in wanted if s and s in haystack)
    return ReadingView(blocks, marked, len(wanted), found, truncated)
