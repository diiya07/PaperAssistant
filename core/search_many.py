"""Search across all loaded papers. Local; nothing is sent anywhere. Uses the same matching as single-paper search
(every typed word must appear in the sentence) and labels each hit with its paper. No paper fills the whole list."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Sequence, Tuple

from core.search import Hit, search_index

PER_PAPER = 8
MAX_TOTAL = 30


@dataclass(frozen=True)
class PaperHit:
    paper: int            # 1-based position of the paper
    name: str
    hit: Hit


def search_many(indexes: Sequence[Tuple[str, List[Tuple[str, str]]]], query: str) -> List[PaperHit]:
    found: List[Tuple[int, int, PaperHit]] = []
    for n, (name, index) in enumerate(indexes, 1):
        for order, h in enumerate(search_index(index, query)[:PER_PAPER]):
            found.append((-h.score, order * 1000 + n, PaperHit(n, name, h)))
    found.sort(key=lambda t: (t[0], t[1]))
    return [p for _, _, p in found[:MAX_TOTAL]]
