"""Full-text search inside one paper (local, no AI). Returns highlight-ready parts."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Tuple

from core.preprocess import split_sentences
from core.sections import SECTION_LABELS, detect_sections

MAX_QUERY_CHARS = 100
MAX_WORDS = 6
MAX_RESULTS = 20


@dataclass
class Hit:
    section: str
    parts: List[Tuple[str, bool]]          # (text, is_match)
    score: int


def query_words(query: str) -> List[str]:
    return re.findall(r"\w+", (query or "")[:MAX_QUERY_CHARS].lower())[:MAX_WORDS]


def build_index(text: str) -> List[Tuple[str, str]]:
    """(section label, sentence) pairs. Build once per paper, then search many times."""
    out: List[Tuple[str, str]] = []
    for canon, body in detect_sections(text).prose_items():
        label = SECTION_LABELS.get(canon, "Text")
        out.extend((label, sent) for sent in split_sentences(body))
    return out


def search_index(index: List[Tuple[str, str]], query: str) -> List[Hit]:
    words = query_words(query)
    if not words or all(len(w) < 2 for w in words):
        return []
    pattern = re.compile("|".join(re.escape(w) for w in sorted(set(words), key=len, reverse=True)), re.I)
    hits: List[Tuple[int, int, Hit]] = []
    for order, (label, sent) in enumerate(index):
        low = sent.lower()
        if not all(w in low for w in words):             # every word must appear (AND)
            continue
        parts, pos, score = [], 0, 0
        for m in pattern.finditer(sent):
            if m.start() > pos:
                parts.append((sent[pos:m.start()], False))
            parts.append((m.group(0), True))
            pos, score = m.end(), score + 1
        if pos < len(sent):
            parts.append((sent[pos:], False))
        hits.append((-score, order, Hit(label, parts, score)))
    hits.sort(key=lambda t: (t[0], t[1]))
    return [h for _, _, h in hits[:MAX_RESULTS]]


def search_paper(text: str, query: str) -> List[Hit]:
    return search_index(build_index(text), query)
