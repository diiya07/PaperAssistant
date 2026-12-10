"""One bibliography file for several papers, in the chosen citation style.

Each entry is formatted by core/citations.py (so the person's corrections and any Crossref details are used), and the list
is arranged the way each style expects: alphabetical by first author for APA, MLA, Harvard and Chicago; numbered in the
order given for IEEE; one record after another for BibTeX (with unique keys) and RIS.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Mapping, Optional, Sequence

from core.citations import _people, format_citation, normalize_style
from core.key_info import KeyInfo

MAX_ITEMS = 50
_BIB_KEY = re.compile(r"^(@\w+\{)([^,\s]+),", re.M)


@dataclass(frozen=True)
class BibItem:
    ki: KeyInfo                                   # detected data with the person's corrections already applied
    file_name: str
    extra: Optional[Mapping[str, str]] = None     # journal, volume, issue, pages, doi (for example from Crossref)


def _sort_key(item: BibItem):
    people = _people(item.ki)
    first = people[0][0].lower() if people else (item.ki.title or item.file_name).lower()
    return (first, item.ki.year or 9999, (item.ki.title or item.file_name).lower())


def _unique_bibtex_keys(entries: List[str]) -> List[str]:
    seen: dict = {}
    out = []
    for e in entries:
        m = _BIB_KEY.search(e)
        if m:
            key = m.group(2)
            n = seen.get(key, 0)
            seen[key] = n + 1
            if n:
                e = _BIB_KEY.sub(lambda mm: f"{mm.group(1)}{key}{chr(ord('a') + n)},", e, count=1)
        out.append(e)
    return out


def build_bibliography(items: Sequence[BibItem], style: Optional[str]) -> str:
    """The bibliography text, or an empty string when there are no items."""
    style = normalize_style(style)
    items = list(items)[:MAX_ITEMS]
    if not items:
        return ""
    if style not in ("IEEE", "BibTeX", "RIS"):
        items = sorted(items, key=_sort_key)
    entries = [format_citation(i.ki, i.file_name, style, i.extra) for i in items]
    if style == "IEEE":
        return "\n\n".join(f"[{n}] {e}" for n, e in enumerate(entries, 1)) + "\n"
    if style == "BibTeX":
        head = (f"% Paper Assistant bibliography ({len(entries)} entries). Metadata was detected automatically "
                "or taken from Crossref; verify before citing.\n\n")
        return head + "\n\n".join(_unique_bibtex_keys(entries)) + "\n"
    return "\n\n".join(entries) + "\n"
