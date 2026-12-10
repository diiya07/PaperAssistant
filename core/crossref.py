"""Complete a citation (journal, volume, issue, pages, DOI) from Crossref. Optional and opt-in for each paper.

What leaves the computer: only the DOI, or the title (first 120 characters) and the first author's family name, sent to
api.crossref.org, a public service. The paper's text and file are never sent.

The answer is UNTRUSTED data. It is read with strict type checks, every string is cleaned and length-limited, and
nothing is applied to a citation automatically: the person sees the candidate (with a title-match score) and chooses.
Network access goes through core/fetch.py (allowlisted host, HTTPS, pinned public address, no cookies, size and time
limits, rate limits).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple
from urllib.parse import quote, urlencode

from core.citations import _clean, clean_extra
from core.fetch import FetchError, fetch_json
from core.security import RateLimiter

BASE = "https://api.crossref.org/works"
SELECT = "DOI,title,author,issued,container-title,volume,issue,page,type"
MAX_AUTHORS = 50
MAX_CANDIDATES = 3
_DOI_IN_TEXT = re.compile(r"(?i)\b(?:doi:?\s*|https?://(?:dx\.)?doi\.org/)?(10\.\d{4,9}/[-._;()/:A-Za-z0-9]{1,200})")
_DOI_FULL = re.compile(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]{1,200}")
_TRAIL = ".,;:)]}"
_WORDS = re.compile(r"[^\W_]{2,}", re.U)


@dataclass(frozen=True)
class Work:
    title: str
    authors: List[str]                      # "Given Family"
    year: Optional[int]
    journal: str = ""
    volume: str = ""
    issue: str = ""
    pages: str = ""
    doi: str = ""
    kind: str = ""

    def extra(self) -> Dict[str, str]:
        """The publication details in the form core/citations.py expects (validated again there)."""
        return clean_extra({"journal": self.journal, "volume": self.volume, "issue": self.issue,
                            "pages": self.pages, "doi": self.doi})


@dataclass(frozen=True)
class Candidate:
    work: Work
    score: float                            # 0 to 1 title similarity with what was asked for (1 for a DOI lookup)


# ------------------------------------------------------------------ finding and parsing
def find_doi(text: str) -> Optional[str]:
    """First DOI in the first part of the paper's text (where the title page usually prints it), or None."""
    for m in _DOI_IN_TEXT.finditer((text or "")[:6000]):
        doi = m.group(1).rstrip(_TRAIL)
        if _DOI_FULL.fullmatch(doi) and not doi.endswith("/"):
            return doi
    return None


def title_similarity(a: str, b: str) -> float:
    ta, tb = {w.lower() for w in _WORDS.findall(a or "")}, {w.lower() for w in _WORDS.findall(b or "")}
    return len(ta & tb) / len(ta | tb) if ta and tb else 0.0


def _first_text(v: Any, limit: int) -> str:
    if isinstance(v, list) and v and isinstance(v[0], str):
        return _clean(v[0], limit)
    return ""


def _text(v: Any, limit: int) -> str:
    return _clean(v, limit) if isinstance(v, str) else ""


def parse_work(item: Any) -> Optional[Work]:
    """A Work from one Crossref record, or None if it is not usable. Never raises on odd input."""
    if not isinstance(item, dict):
        return None
    title = _first_text(item.get("title"), 300)
    doi = _text(item.get("DOI"), 220)
    if not title and not doi:
        return None
    authors: List[str] = []
    raw = item.get("author")
    for a in (raw if isinstance(raw, list) else [])[:MAX_AUTHORS]:
        if not isinstance(a, dict):
            continue
        given, family = _text(a.get("given"), 60), _text(a.get("family"), 60)
        name = f"{given} {family}".strip() if family else _text(a.get("name"), 80)
        if name:
            authors.append(name)
    year = None
    parts = (item.get("issued") or {}).get("date-parts") if isinstance(item.get("issued"), dict) else None
    if isinstance(parts, list) and parts and isinstance(parts[0], list) and parts[0] and isinstance(parts[0][0], int) \
            and not isinstance(parts[0][0], bool) and 1900 <= parts[0][0] <= date.today().year + 1:
        year = parts[0][0]
    volume, issue = item.get("volume"), item.get("issue")
    return Work(title, authors, year, _first_text(item.get("container-title"), 200),
                _text(volume, 20) if isinstance(volume, str) else "", _text(issue, 20) if isinstance(issue, str) else "",
                _text(item.get("page"), 30), doi, _text(item.get("type"), 40))


# ------------------------------------------------------------------ lookups
def _get(url: str, fetch: Optional[Callable], limiter: Optional[RateLimiter]) -> dict:
    return (fetch or fetch_json)(url, session_limiter=limiter)


def lookup_doi(doi: str, fetch: Optional[Callable] = None, session_limiter: Optional[RateLimiter] = None) -> Candidate:
    """Details of one DOI. Raises FetchError (plain message) when it cannot be found or read."""
    doi = (doi or "").strip()
    if not _DOI_FULL.fullmatch(doi):
        raise FetchError("That does not look like a DOI (for example 10.1234/abc.5).")
    doc = _get(f"{BASE}/{quote(doi, safe='/:;()')}", fetch, session_limiter)
    work = parse_work(doc.get("message"))
    if work is None:
        raise FetchError("Crossref has no usable record for that DOI.")
    return Candidate(work, 1.0)


def search_works(title: str, first_author_family: str = "", fetch: Optional[Callable] = None,
                 session_limiter: Optional[RateLimiter] = None) -> List[Candidate]:
    """Up to three candidate records for a title, best match first. The caller shows them; nothing is applied here."""
    title = re.sub(r"\s+", " ", (title or "")).strip()[:120]
    if len(title) < 8:
        raise FetchError("The title is too short to search for.")
    family = re.sub(r"\s+", " ", first_author_family or "").strip()[:40]
    while True:
        query = (title + " " + family).strip()
        url = f"{BASE}?" + urlencode({"query.bibliographic": query, "rows": MAX_CANDIDATES, "select": SELECT}, quote_via=quote)
        if len(url) <= 500 or (len(title) <= 8 and not family):    # non-ASCII text grows when percent-encoded
            break
        if len(title) > 8:
            title = title[:-8].rstrip()
        else:
            family = family[:-4]
    doc = _get(url, fetch, session_limiter)
    msg = doc.get("message")
    items = msg.get("items") if isinstance(msg, dict) else None
    out: List[Candidate] = []
    for item in (items if isinstance(items, list) else [])[:MAX_CANDIDATES]:
        work = parse_work(item)
        if work and work.title:
            out.append(Candidate(work, round(title_similarity(title, work.title), 2)))
    return sorted(out, key=lambda c: -c.score)


def fields_for(work: Work) -> Tuple[str, str, str, Dict[str, str]]:
    """(title, authors text, year text, publication details) ready to put into the citation form."""
    return work.title, "; ".join(work.authors), str(work.year) if work.year else "", work.extra()
