"""End-to-end analysis of one validated file. No network calls, no LLM."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from core import cjk
from core.config import LIMITS
from core.contributions import Contribution, find_contributions
from core.extractors import extract_text
from core.gap_hints import GapHint, find_gap_hints
from core.gaps import Gaps, find_gaps
from core.insights import Insights, compute_insights
from core.key_info import KeyInfo, extract_key_info
from core.preprocess import clean_text, split_sentences
from core.quality import CheckItem, quality_checklist
from core.references import ReferenceStats, analyze_references
from core.section_summaries import summarize_all_sections
from core.sections import Sections, detect_sections
from core.summarizer import Sentence, rank_sentences, select
from core.validators import ValidatedFile


@dataclass
class PaperAnalysis:
    name: str
    sha256: str
    pages: Optional[int]
    truncated: bool
    word_count: int
    sections_found: List[str]
    has_sections: bool
    summaries: Dict[int, str]
    section_summaries: Dict[str, Optional[str]]
    key_info: KeyInfo
    gaps: Gaps
    insights: Insights
    body_text: str = field(repr=False)     # prose only (no references/acknowledgements)
    text: str = field(repr=False)          # kept in session memory only (used by Q&A later)
    # Added in v14. All have defaults so older code that builds a PaperAnalysis keeps working.
    contributions: List[Contribution] = field(default_factory=list)
    quality: List[CheckItem] = field(default_factory=list)
    sentences: List[Sentence] = field(default_factory=list, repr=False)               # for custom-length summaries
    section_text: List[Tuple[str, str]] = field(default_factory=list, repr=False)     # (canon, body): Q&A source labels
    notes: List[str] = field(default_factory=list)                                    # e.g. "Read with OCR (3 of 3 pages)"
    references: Optional[ReferenceStats] = None                                       # None when no list was found
    gap_hints: List[GapHint] = field(default_factory=list)                            # rule-based "possible gaps to check"


def analyze_document(vf: ValidatedFile) -> PaperAnalysis:
    doc = extract_text(vf)
    text = clean_text(doc.text)
    sections: Sections = detect_sections(text)

    sentences: List[Sentence] = []
    for canon, body in sections.prose_items():
        sentences.extend(Sentence(s, canon) for s in split_sentences(body))
    ranked = rank_sentences(sentences)
    summaries = {n: select(ranked, n) for n in LIMITS.summary_lengths}
    body_text = "\n".join(b for _, b in sections.prose_items())
    word_count = cjk.word_count(text)
    gaps = find_gaps(text, sections)
    insights = compute_insights(word_count, [s.text for s in sentences], sections, body_text,
                                select(ranked, LIMITS.tldr_words))

    key_info = extract_key_info(text, sections, doc.meta_title)
    contributions = find_contributions(sections)

    return PaperAnalysis(
        name=vf.name,
        sha256=vf.sha256,
        pages=doc.pages,
        truncated=doc.truncated,
        word_count=word_count,
        sections_found=sections.found,
        has_sections=sections.has_structure,
        summaries=summaries,
        section_summaries=summarize_all_sections(sections) if sections.has_structure else {},
        key_info=key_info,
        gaps=gaps,
        insights=insights,
        body_text=body_text,
        text=text,
        contributions=contributions,
        quality=quality_checklist(sections, gaps, text),
        sentences=sentences,
        section_text=list(sections.prose_items()),
        notes=list(doc.notes) + ([n] if (n := cjk.note(text)) else []),
        references=analyze_references(sections.get("references")),
        gap_hints=find_gap_hints(text, key_info, gaps, contributions),
    )
