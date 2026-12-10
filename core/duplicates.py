"""Spot the same paper loaded twice, or two versions of one paper.

Papers are compared by the overlap of their 5-word shingles (runs of five consecutive content words). Identical text
gives about 100%; a revised version that adds or removes a section still overlaps strongly, which is measured both as
Jaccard overlap and as "how much of the smaller paper is contained in the larger". Local; nothing is stored.
"""
from __future__ import annotations

import zlib
from dataclasses import dataclass
from typing import List, Sequence, Set, Tuple

from core.preprocess import tokenize

SHINGLE = 5
MAX_TOKENS = 200_000
MAX_PAPERS = 20
SAME = 0.85                      # Jaccard overlap at or above this: the same paper
VERSION_JACCARD = 0.5
VERSION_CONTAINED = 0.8


@dataclass(frozen=True)
class Related:
    a: int                       # 0-based positions in the list that was given
    b: int
    similarity: float            # Jaccard overlap, 0 to 1
    kind: str                    # "same" or "version"


def shingles(text: str) -> Set[int]:
    toks = tokenize(text or "")[:MAX_TOKENS]
    return {zlib.crc32(" ".join(toks[i:i + SHINGLE]).encode("utf-8")) for i in range(max(0, len(toks) - SHINGLE + 1))}


def find_related(papers: Sequence[Tuple[str, str]]) -> List[Related]:
    """papers: [(name, text)]. Returns every pair that looks like the same paper or two versions of it."""
    sets = [shingles(text) for _, text in list(papers)[:MAX_PAPERS]]
    out: List[Related] = []
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            a, b = sets[i], sets[j]
            if len(a) < 20 or len(b) < 20:                   # too short to say anything
                continue
            inter = len(a & b)
            jac, contained = inter / len(a | b), inter / min(len(a), len(b))
            if jac >= SAME:
                out.append(Related(i, j, round(jac, 2), "same"))
            elif jac >= VERSION_JACCARD or contained >= VERSION_CONTAINED:
                out.append(Related(i, j, round(jac, 2), "version"))
    return out
