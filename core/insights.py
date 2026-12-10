"""Paper-at-a-glance insights: reading time, readability, keywords, abbreviations. Rule-based, local."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

from core import cjk
from core.preprocess import STOPWORDS
from core.sections import Sections

WORDS_PER_MINUTE = 230
GENERIC = frozenset("""paper papers study studies result results method methods approach proposed propose used using
based also however shown shows found work section figure table number different several order case given well
large small high low first second third new many most much each both can may one two three et al""".split())
_TOK = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")
_ABBR_STOP = {"of", "and", "for", "the", "in", "on", "to", "a", "an", "with", "by"}


@dataclass
class Insights:
    reading_minutes: int = 1
    reading_ease: float = 0.0
    reading_label: str = ""
    tldr: str = ""
    keywords: List[Tuple[str, int]] = field(default_factory=list)
    section_words: Dict[str, int] = field(default_factory=dict)
    abbreviations: List[Tuple[str, str]] = field(default_factory=list)


def _syllables(word: str) -> int:
    w = word.lower()
    n = len(re.findall(r"[aeiouy]+", w))
    if n > 1 and w.endswith("e") and not w.endswith(("le", "ee")):
        n -= 1
    return max(1, n)


def reading_ease(sentences: Sequence[str]) -> float:
    """Flesch reading ease (0 = very hard, 100 = very easy), on up to ~60k words."""
    words = syll = sents = 0
    for s in sentences:
        toks = re.findall(r"[A-Za-z]+", s)
        if not toks:
            continue
        sents += 1
        words += len(toks)
        syll += sum(_syllables(t[:30]) for t in toks)
        if words > 60_000:
            break
    if words < 30 or sents == 0:
        return 0.0
    score = 206.835 - 1.015 * (words / sents) - 84.6 * (syll / words)
    return round(max(0.0, min(100.0, score)), 1)


def reading_label(score: float, words: int) -> str:
    if words < 30:
        return "Too short to rate"
    if score >= 60:
        return "Easy to read"
    if score >= 40:
        return "Moderate"
    if score >= 20:
        return "Difficult (typical for research papers)"
    return "Very difficult"


_CLAUSE_BREAK = re.compile(r"[,;:()\[\]{}\"\u201c\u201d\u2014\u2013]|\s-\s")
MAX_PHRASES = 6


def _runs(clause: str, ok) -> List[List[str]]:
    """Runs of consecutive usable words that are separated only by spaces (no digits, no punctuation)."""
    runs: List[List[str]] = []
    cur: List[str] = []
    prev_end = -1
    for m in _TOK.finditer(clause):
        t = m.group(0)
        adjacent = prev_end >= 0 and not clause[prev_end:m.start()].strip()
        if ok(t) and (adjacent or not cur):
            cur.append(t)
        elif ok(t):
            runs.append(cur)
            cur = [t]
        else:
            if cur:
                runs.append(cur)
            cur = []
        prev_end = m.end()
    if cur:
        runs.append(cur)
    return runs


def keywords(sentences: Sequence[str], top: int = 10) -> List[Tuple[str, int]]:
    """Key terms: up to 3-word phrases ('convolutional neural network') first, then single words.

    Phrases are built only from words that are not stopwords or generic filler, never cross a comma, bracket or
    number, and a shorter phrase is dropped when it appears almost only inside a longer chosen one.
    """
    uni: Counter = Counter()
    bi: Counter = Counter()
    tri: Counter = Counter()

    def ok(w: str) -> bool:
        return 3 <= len(w) <= 30 and w not in STOPWORDS and w not in GENERIC

    for s in sentences:
        for clause in _CLAUSE_BREAK.split(s.lower()):
            for run in _runs(clause, ok):
                uni.update(run)
                bi.update(" ".join(run[i:i + 2]) for i in range(len(run) - 1))
                tri.update(" ".join(run[i:i + 3]) for i in range(len(run) - 2))

    chosen: List[Tuple[str, int]] = [(k, c) for k, c in tri.most_common(12) if c >= 2][:3]
    for k, c in bi.most_common(20):
        if len(chosen) >= MAX_PHRASES or c < 2:
            continue
        # drop a bigram that lives almost only inside a chosen trigram (padded with spaces = whole-word match)
        if any(f" {k} " in f" {t} " and c <= 1.5 * tc for t, tc in chosen if len(t.split()) == 3):
            continue
        chosen.append((k, c))
    used = {w for k, _ in chosen for w in k.split()}
    for k, c in uni.most_common(60):
        if len(chosen) >= top:
            break
        if k not in used and c >= 2:
            chosen.append((k, c))
    return sorted(chosen, key=lambda t: -t[1])[:top]


def abbreviations(text: str, limit: int = 12) -> List[Tuple[str, str]]:
    """Finds 'Long Form (ABBR)' definitions whose initials really spell the abbreviation."""
    out: List[Tuple[str, str]] = []
    seen = set()
    for m in re.finditer(r"\(([A-Z][A-Za-z\-]{1,9})\)", text):
        abbr = m.group(1)
        core = abbr[:-1] if abbr.endswith("s") and len(abbr) > 2 and abbr[:-1].isupper() else abbr
        letters = [c for c in core.upper() if c.isalpha()]
        if len(letters) < 2 or abbr in seen:
            continue
        before = re.findall(r"[A-Za-z][A-Za-z\-]*", text[max(0, m.start() - 120): m.start()])
        for n in range(len(letters), len(letters) + 3):
            cand = before[-n:]
            if len(cand) < n:
                break
            initials = "".join(w[0] for w in cand if w.lower() not in _ABBR_STOP).upper()
            if initials == "".join(letters) and cand[0].lower() not in _ABBR_STOP:
                seen.add(abbr)
                out.append((abbr, " ".join(cand)))
                break
        if len(out) >= limit:
            break
    return out


def compute_insights(word_count: int, sentences: Sequence[str], sections: Sections,
                     body_text: str, tldr: str) -> Insights:
    asian = cjk.is_cjk_text(body_text)                # Chinese / Japanese: the Flesch score and English phrases do not apply
    ease = 0.0 if asian else reading_ease(sentences)
    return Insights(
        reading_minutes=max(1, round(word_count / WORDS_PER_MINUTE)),
        reading_ease=ease,
        reading_label="Not available for Chinese or Japanese" if asian else reading_label(ease, word_count),
        tldr=tldr,
        keywords=cjk.keywords(sentences) if asian else keywords(sentences),
        section_words={c: cjk.word_count(sections.get(c)) for c in sections.found if sections.get(c).strip()},
        abbreviations=abbreviations(body_text),
    )
