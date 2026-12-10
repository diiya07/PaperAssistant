"""Reference-list statistics: how many references, which years, which authors are cited most.

Rule-based pattern matching on the text of the References section (local, no AI). It handles numbered lists
("[1] ...", "1. ..."), one-entry-per-block lists and author-year lists. PDF text extraction can merge or split
entries (two-column layouts especially), so every number is an estimate and the UI says so.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional, Tuple

MAX_ENTRIES = 1500
MAX_ENTRY_CHARS = 800
MAX_LINE_CHARS = 600
MIN_ENTRY_CHARS = 25
MAX_AUTHORS_PER_ENTRY = 20
TOP_AUTHORS = 10

_NUMBERED = re.compile(r"^\s*(?:\[(\d{1,3})\]|\((\d{1,3})\)|(\d{1,3})[.)])\s+(?=\S)")
_HEADING = re.compile(r"^\s*(?:references?|bibliography|works cited|literature cited)\s*:?\s*$", re.I)
_SURNAME_FIRST_START = re.compile(r"^[A-Z][\w'\u2019\-]+(?: [A-Z][\w'\u2019\-]+)?,\s+(?:[A-Z]\.|[A-Z][a-z]+\b)")
_PAREN_YEAR = re.compile(r"\(\s*((?:19|20)\d{2})[a-z]?\s*\)")
_END_YEAR = re.compile(r"((?:19|20)\d{2})[a-z]?\s*[.,;)]?\s*$")
_ANY_YEAR = re.compile(r"(?<![\d.:/\-])((?:19|20)\d{2})(?![\d.:/])")
_AUTHOR_END = re.compile(r"\(\s*(?:19|20)\d{2}[a-z]?\s*\)|[\"\u201c\u201d]|\bet al\b")
_NAME = r"[A-Z][\w'\u2019\-]{1,24}"
_SURNAME_FIRST = re.compile(rf"\b({_NAME}),\s+((?:[A-Z]\.\s?-?){{1,3}})")
_INITIALS_FIRST_START = re.compile(rf"^\s*(?:[A-Z]\.\s?-?){{1,3}}\s*{_NAME}")
_INITIALS_FIRST = re.compile(rf"\b((?:[A-Z]\.\s?-?){{1,3}})\s*({_NAME})")
_VANCOUVER = re.compile(rf"\b({_NAME}) ([A-Z]{{1,3}})\b(?=[,.])")


@dataclass(frozen=True)
class ReferenceStats:
    count: int
    with_year: int
    years: Dict[int, int]                                   # year -> number of references, ascending by year
    top_authors: List[Tuple[str, int]] = field(default_factory=list)      # authors cited at least twice
    oldest: Optional[int] = None
    newest: Optional[int] = None
    median_year: Optional[int] = None

    @property
    def recent_share(self) -> Optional[float]:
        """Share of dated references from the 5 newest calendar years relative to this year."""
        if not self.with_year:
            return None
        cutoff = date.today().year - 5
        return sum(n for y, n in self.years.items() if y >= cutoff) / self.with_year


# ------------------------------------------------------------------ splitting
def _lines(body: str) -> List[str]:
    out = []
    for raw in (body or "").split("\n"):
        line = re.sub(r"\s+", " ", raw).strip()[:MAX_LINE_CHARS]
        out.append("" if _HEADING.match(line) else line)
    return out


def _split_numbered(lines: List[str]) -> Optional[List[str]]:
    starts = [i for i, l in enumerate(lines) if _NUMBERED.match(l)]
    nums = [int(next(g for g in _NUMBERED.match(lines[i]).groups() if g)) for i in starts]
    if len(starts) < 3 and nums != [1, 2]:                 # a list of exactly two is accepted when numbered 1, 2
        return None
    entries: List[str] = []
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        block = " ".join(l for l in lines[i:end] if l)
        entries.append(_NUMBERED.sub("", block, count=1))
    return entries


def _split_blocks(lines: List[str]) -> Optional[List[str]]:
    blocks, cur = [], []
    for l in lines + [""]:
        if l:
            cur.append(l)
        elif cur:
            blocks.append(" ".join(cur))
            cur = []
    long_enough = [b for b in blocks if len(b) >= MIN_ENTRY_CHARS]
    return long_enough if len(long_enough) >= 3 and len(long_enough) >= 0.6 * len(blocks) else None


def _has_year(text: str) -> bool:
    return bool(_ANY_YEAR.search(text))


def _split_author_year(lines: List[str]) -> List[str]:
    """New entry when a line starts like 'Surname, I.' and the entry collected so far already has a year."""
    entries: List[str] = []
    cur: List[str] = []
    for l in lines:
        if not l:
            continue
        if cur and _SURNAME_FIRST_START.match(l) and _has_year(" ".join(cur)):
            entries.append(" ".join(cur))
            cur = []
        cur.append(l)
    if cur:
        entries.append(" ".join(cur))
    return entries


def split_entries(body: str) -> List[str]:
    lines = _lines(body)
    entries = _split_numbered(lines) or _split_blocks(lines) or _split_author_year(lines)
    out = [e[:MAX_ENTRY_CHARS] for e in entries if len(e) >= MIN_ENTRY_CHARS]
    return out[:MAX_ENTRIES]


# ------------------------------------------------------------------ years and authors
def entry_year(entry: str) -> Optional[int]:
    """Publication year of one entry: year in brackets, else a year at the end, else the last stand-alone year."""
    limit = date.today().year + 1
    for pat in (_PAREN_YEAR, _END_YEAR):
        m = pat.search(entry)
        if m and 1900 <= int(m.group(1)) <= limit:
            return int(m.group(1))
    years = [int(y) for y in _ANY_YEAR.findall(entry) if 1900 <= int(y) <= limit]
    return years[-1] if years else None


def entry_authors(entry: str) -> List[str]:
    """Author keys such as 'Sharma, A.' (family name and first initial) found before the title."""
    m = _AUTHOR_END.search(entry)
    seg = entry[: m.start()] if m else entry[:160]
    seg = seg[:300]
    found: List[Tuple[str, str]] = []
    if _INITIALS_FIRST_START.match(seg):
        found = [(sur, ini) for ini, sur in _INITIALS_FIRST.findall(seg)]
    else:
        found = [(sur, ini) for sur, ini in _SURNAME_FIRST.findall(seg)]
        if not found:
            found = [(sur, ini) for sur, ini in _VANCOUVER.findall(seg)]
    keys, seen = [], set()
    for sur, ini in found[:MAX_AUTHORS_PER_ENTRY]:
        first = next((c for c in ini if c.isalpha()), "")
        key = f"{sur}, {first}." if first else sur
        if key not in seen:                                 # an author counts once per reference
            seen.add(key)
            keys.append(key)
    return keys


def analyze_references(body: str) -> Optional[ReferenceStats]:
    """Statistics for the text of a References section, or None when no entries could be found."""
    entries = split_entries(body)
    if not entries:
        return None
    years = Counter(y for y in (entry_year(e) for e in entries) if y)
    authors: Counter = Counter()
    for e in entries:
        authors.update(entry_authors(e))
    top = [(a, n) for a, n in sorted(authors.items(), key=lambda kv: (-kv[1], kv[0])) if n >= 2][:TOP_AUTHORS]
    ordered = dict(sorted(years.items()))
    expanded = sorted(y for y, n in ordered.items() for _ in range(n))
    return ReferenceStats(
        count=len(entries), with_year=sum(ordered.values()), years=ordered, top_authors=top,
        oldest=min(ordered) if ordered else None, newest=max(ordered) if ordered else None,
        median_year=expanded[len(expanded) // 2] if expanded else None)
