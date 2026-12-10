"""Custom-length extractive summaries (50 to 800 words).

The preset lengths are computed when a paper is analysed. A custom length re-ranks the stored sentences on demand
(same TF-IDF + TextRank method, still local) and is cached inside `analysis.summaries`, so the existing exports
work with it unchanged. Only a few custom lengths are kept per paper, which bounds memory.
"""
from __future__ import annotations

from core.config import LIMITS
from core.pipeline import PaperAnalysis
from core.summarizer import rank_sentences, select


def clamp_words(words) -> int:
    """Whole number of words inside the allowed range. Raises ValueError for non-numeric input."""
    try:
        n = int(words)
    except (TypeError, ValueError):
        raise ValueError("The summary length must be a whole number of words.")
    return max(LIMITS.summary_min_words, min(LIMITS.summary_max_words, n))


def ensure_summary(a: PaperAnalysis, words) -> str:
    """The extractive summary of about `words` words, computed once and cached on the analysis."""
    n = clamp_words(words)
    if n in a.summaries:
        return a.summaries[n]
    text = select(rank_sentences(a.sentences), n)
    custom = [k for k in a.summaries if k not in LIMITS.summary_lengths]
    while len(custom) >= LIMITS.summary_custom_cache:
        del a.summaries[custom.pop(0)]
    a.summaries[n] = text
    return text
