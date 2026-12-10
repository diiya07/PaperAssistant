"""Which part of the paper an answer is based on.

Two independent signals are shown, and they are labelled differently because they are not equally reliable:
  * "cited": the model wrote an excerpt number such as [2] in its answer (only numbers that exist are kept).
  * "closest": a local wording-overlap score between the answer and each excerpt (no AI involved).
Neither proves where the model got its information, so the UI keeps the advice to verify against the paper.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Sequence, Set, Tuple

from core.preprocess import tokenize
from core.sections import SECTION_LABELS

_CITE = re.compile(r"\[(\d{1,2})\]")
_MATCH_CHARS = 80            # leading characters of an excerpt used to find its section
CLOSEST_MIN_OVERLAP = 0.25   # share of an answer's distinct words that must also appear in the excerpt
MAX_CLOSEST = 2


@dataclass(frozen=True)
class Source:
    number: int          # 1-based, same number the model saw in the prompt
    section: str         # label such as "Methodology", or "Paper text" when unknown
    text: str
    cited: bool          # the model referred to this excerpt as [number]
    closest: bool        # best local wording match with the answer


def parse_citations(answer: str, n_excerpts: int) -> Set[int]:
    """Excerpt numbers the model mentioned as [n]. Numbers outside 1..n_excerpts are ignored."""
    return {int(m) for m in _CITE.findall(answer or "") if 1 <= int(m) <= n_excerpts}


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def section_of(excerpt: str, section_text: Sequence[Tuple[str, str]]) -> str:
    """Label of the section whose text contains the start of this excerpt."""
    head = _norm(excerpt)[:_MATCH_CHARS]
    if not head:
        return "Paper text"
    for canon, body in section_text:
        if head in _norm(body):
            return SECTION_LABELS.get(canon, "Paper text")
    return "Paper text"


def _overlap(answer_tokens: Set[str], excerpt: str) -> float:
    if not answer_tokens:
        return 0.0
    return len(answer_tokens & set(tokenize(excerpt))) / len(answer_tokens)


def build_sources(excerpts: Sequence[str], answer: str,
                  section_text: Sequence[Tuple[str, str]] = ()) -> List[Source]:
    cited = parse_citations(answer, len(excerpts))
    tokens = set(tokenize(re.sub(r"\[\d{1,2}\]", " ", answer or "")))
    scores = [_overlap(tokens, e) for e in excerpts]
    ranked = sorted(range(len(excerpts)), key=lambda i: -scores[i])
    closest = {i for i in ranked[:MAX_CLOSEST] if scores[i] >= CLOSEST_MIN_OVERLAP}
    return [Source(i + 1, section_of(e, section_text), e, (i + 1) in cited, i in closest)
            for i, e in enumerate(excerpts)]
