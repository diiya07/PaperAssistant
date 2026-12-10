"""'By section' summary: the same TF-IDF + TextRank ranking, but the word budget is shared across the paper's sections.

A plain global ranking tends to pile sentences into the abstract and introduction. Here every section that exists gets a
share of the words (more for results, fewer for background), the best non-repeating sentences are taken inside each
share, and the result is shown in reading order under a heading. Every sentence is still copied from the paper.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from core.section_summaries import DISPLAY_ORDER, label

QUOTAS: Dict[str, float] = {"abstract": 0.18, "introduction": 0.12, "related_work": 0.06, "methodology": 0.20,
                            "results": 0.28, "discussion": 0.10, "limitations": 0.05, "conclusion": 0.12}
OTHER = 0.08
REDUNDANCY = 0.55
MUST_HAVE = ("abstract", "methodology", "results", "conclusion")   # always represented when present
MIN_BUDGET = 22            # other sections with a smaller share than this are skipped, so the summary stays tight


@dataclass(frozen=True)
class Part:
    section: str           # canonical name
    heading: str
    sentences: List[str]


def select_balanced(ranked, target_words: int) -> List[Part]:
    """ranked: core.summarizer.Ranked (sentences in document order, scores, words, sim)."""
    n = len(ranked.sentences)
    if n == 0:
        return []
    by_sec: Dict[str, List[int]] = {}
    for i, s in enumerate(ranked.sentences):
        by_sec.setdefault(s.section if s.section in QUOTAS else "other", []).append(i)
    weights = {k: QUOTAS.get(k, OTHER) for k in by_sec}
    total_w = sum(weights.values()) or 1.0
    chosen_all: List[int] = []
    picked: Dict[str, List[int]] = {}
    for sec, idxs in by_sec.items():
        budget = target_words * weights[sec] / total_w
        if sec in MUST_HAVE:
            budget = max(budget, 20)
        elif budget < MIN_BUDGET and len(by_sec) > 1:
            continue
        cap, used, chosen = budget * 1.25, 0, []
        for i in sorted(idxs, key=lambda k: -float(ranked.scores[k])):
            w = int(ranked.words[i])
            if used + w > cap and chosen:
                continue
            if used + w > budget * 1.7:
                continue
            if any(float(ranked.sim[i, j]) > REDUNDANCY for j in chosen_all):
                continue
            chosen.append(i)
            chosen_all.append(i)
            used += w
            if used >= budget * 0.9:
                break
        if chosen:
            picked[sec] = sorted(chosen)
    order = [s for s in DISPLAY_ORDER if s in picked] + [s for s in picked if s not in DISPLAY_ORDER]
    return [Part(sec, label(sec) if sec != "other" else "Other highlights",
                 [ranked.sentences[i].text for i in picked[sec]]) for sec in order]


def balanced_summary(a, words: int) -> List[Part]:
    """Cached on the analysis object, so switching views does not re-rank the paper."""
    from core.summarizer import rank_sentences          # imported late: scikit-learn is only needed here

    cache = a.__dict__.setdefault("_balanced_cache", {})
    if words in cache:
        return cache[words]
    parts = select_balanced(rank_sentences(a.sentences), words) if getattr(a, "sentences", None) else []
    while len(cache) >= 4:
        cache.pop(next(iter(cache)))
    cache[words] = parts
    return parts
