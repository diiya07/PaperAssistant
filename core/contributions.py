"""Contributions box: sentences where the authors say what they propose, present or contribute.

Rule-based and local (no AI). Every returned sentence is copied from the paper. English cues only.
Looks at the abstract, introduction, discussion and conclusion (or the whole text when the paper has no
recognisable headings), skips future-work statements, and understands bullet lists that follow a lead-in
such as "Our contributions are as follows:".
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Tuple

from core.preprocess import split_sentences, tokenize
from core.sections import SECTION_LABELS, Sections

MAX_ITEMS = 6
MIN_WORDS, MAX_WORDS = 6, 70
MAX_SENTENCES_PER_SECTION = 1500           # keeps worst-case time bounded on huge inputs
_SCAN = ("abstract", "introduction", "discussion", "conclusion")

_VERBS = r"(?:propose|present|introduce|develop|design|devise|put forward)"
_CUE = re.compile(
    rf"\b(?:we (?:hereby |also |first |here )?{_VERBS}d?\b(?!\s+(?:that|the (?:results?|findings|remainder|rest)\b))"
    rf"|we (?:make|offer|provide|list) (?:the following |\w+ )?(?:main |key |major )?contributions?"
    rf"|we contribute\b"
    rf"|(?:this|the present|our) (?:paper|work|study|article|research|thesis)\s+(?:also )?{_VERBS}s\b"
    rf"|(?:this|the present) (?:paper|work|study|article|research|thesis)\s+makes\b"
    rf"|our (?:main |key |major |primary |principal )?(?:contributions?|novelty)\b"
    rf"|(?:main|key|major|primary|principal) contributions?\b"
    rf"|the contributions? of this\b"
    rf"|(?:is|are) (?:proposed|introduced) in this (?:paper|work|study))", re.I)
_NOT_THIS = re.compile(r"\b(?:future|plan to|intend to|hope to|will (?:propose|present|introduce|develop)|"
                       r"in the future|next step)\b", re.I)
_LEAD_IN = re.compile(r"(?:contributions?|novelty)[^.!?]{0,80}(?:follow\w*|include\w*|are|is|summari[sz]ed)[^.!?]{0,40}:\s*$", re.I)
_MARKER = re.compile(r"^\s*(?:[\u2022\u25cf\u25aa\u25e6\u2023\u2043\-\u2013\u2014*]|\(?\d{1,2}[.)]|\((?:[ivx]{1,4}|[a-z])\)|[ivx]{1,4}[.)]|[a-z][.)])\s+(?=\S)",
                     re.I)
_TAIL = re.compile(r"[\s;,]+(?:and|or)?\s*$", re.I)


@dataclass(frozen=True)
class Contribution:
    text: str
    section: str          # label such as "Abstract" or "Introduction"


def _words(s: str) -> int:
    return len(s.split())


def _split_lists(body: str) -> Tuple[List[str], str]:
    """Pull bullet items that follow a 'contributions are:' lead-in out of the text.

    Returns (items, remaining text without those lines).
    """
    lines = body.split("\n")
    items: List[str] = []
    keep: List[str] = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        keep.append(lines[i])
        i += 1
        if not (line and _LEAD_IN.search(line)):
            continue
        found: List[str] = []
        while i < len(lines) and len(found) < 8:
            nxt = lines[i].strip()
            if not nxt:
                if found:
                    break
                i += 1
                continue
            m = _MARKER.match(nxt)
            if m:
                found.append(nxt[m.end():].strip())
            elif found and not re.search(r"[.;!?]$", found[-1]):
                found[-1] += " " + nxt                # wrapped continuation of the previous item
            else:
                break
            i += 1
        items.extend(found)
    return items, "\n".join(keep)


def _clean_item(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    s = _TAIL.sub("", s)
    return (s[:1].upper() + s[1:]) if s else s


def _similar(a: str, b: str) -> bool:
    ta, tb = set(tokenize(a)), set(tokenize(b))
    return bool(ta and tb) and len(ta & tb) / len(ta | tb) >= 0.7


def find_contributions(sections: Sections, limit: int = MAX_ITEMS) -> List[Contribution]:
    out: List[Contribution] = []

    def add(text: str, label: str) -> None:
        text = _clean_item(text)
        if not MIN_WORDS - 3 <= _words(text) <= MAX_WORDS or _NOT_THIS.search(text):
            return
        if any(_similar(text, c.text) for c in out):
            return
        if len(out) < limit:
            out.append(Contribution(text, label))

    structured = sections.has_structure
    for canon, body in sections.prose_items():
        if structured and canon not in _SCAN:
            continue
        label = SECTION_LABELS.get(canon, "Text")
        list_items, rest = _split_lists(body)
        for item in list_items:
            add(item, label)
        for sent in split_sentences(rest)[:MAX_SENTENCES_PER_SECTION]:
            if sent.endswith(":") or not MIN_WORDS <= _words(sent) <= MAX_WORDS:
                continue                              # a bare lead-in ends with ':' and says nothing itself
            if _CUE.search(sent) and not _NOT_THIS.search(sent):
                add(sent, label)
    return out
