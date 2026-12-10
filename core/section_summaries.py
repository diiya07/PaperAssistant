"""Section-wise summaries for every section that is present.

The original four (introduction, methodology, results, conclusion) come from core.sections.summarize_sections
and are unchanged. Abstract, related work, discussion and limitations are added only when the paper has them
(about 40 words or more), so the page never shows empty boxes for sections the paper does not contain.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from core.config import LIMITS
from core.preprocess import split_sentences, unwrap
from core.sections import SECTION_LABELS, Sections, summarize_sections

CORE_ORDER = ("introduction", "methodology", "results", "conclusion")          # always listed, as before
OPTIONAL_ORDER = ("abstract", "related_work", "discussion", "limitations")      # listed only when present
DISPLAY_ORDER = ("abstract", "introduction", "related_work", "methodology", "results", "discussion",
                 "limitations", "conclusion")
MIN_SECTION_WORDS = 40


def _summarize(body: str, canon: str, words: int) -> Optional[str]:
    from core.summarizer import Sentence, rank_sentences, select

    if len(unwrap(body).split()) < MIN_SECTION_WORDS:
        return None
    sents = [Sentence(s, canon) for s in split_sentences(unwrap(body))]
    return select(rank_sentences(sents), words) or None


def summarize_all_sections(sections: Sections, words: Optional[int] = None) -> Dict[str, Optional[str]]:
    """The four original summaries plus any of abstract / related_work / discussion / limitations that exist."""
    words = words or LIMITS.section_summary_words
    out = summarize_sections(sections, words)
    for canon in OPTIONAL_ORDER:
        text = _summarize(sections.get(canon), canon, words)
        if text:
            out[canon] = text
    if out.get("discussion"):
        # The original Results summary also reads the Discussion. With a Discussion box of its own, summarize
        # Results alone so the two boxes do not repeat each other.
        out["results"] = _summarize(sections.get("results"), "results", words)
    return out


def shown_sections(section_summaries: Dict[str, Optional[str]]) -> List[str]:
    """Canonical names to display, in reading order: the core four always, optional ones when summarized."""
    return [c for c in DISPLAY_ORDER if c in CORE_ORDER or section_summaries.get(c)]


def label(canon: str) -> str:
    return SECTION_LABELS.get(canon, canon.replace("_", " ").title())
