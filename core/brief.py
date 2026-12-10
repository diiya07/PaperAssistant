"""Executive brief: a short, structured read of ONE paper built only from what the analysis already found.

Nothing is generated. Every sentence is copied from the paper (findings, stated contributions, the results /
discussion / conclusion digests); numbers are the detected metric values. The brief picks a few distinct,
informative sentences, prefers ones that carry numbers or result wording, and never repeats the overview.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Tuple

from core.polish import tidy, tidy_sentence
from core.preprocess import split_sentences

OVERVIEW_WORDS = 90
MAX_TAKEAWAYS = 5
MAX_PER_LABEL = 2
CLIP = 260
_DIGIT = re.compile(r"\d")
_RESULT_CUE = re.compile(r"(?i)\b(outperform\w*|improv\w+|achiev\w+|reduc\w+|increas\w+|signific\w+|higher|lower|"
                         r"accuracy|error|found|show\w*|demonstrat\w+|reveal\w*|conclude\w*)\b")
_BASE = {"Finding": 3.0, "Contribution": 2.6, "Results": 2.4, "Conclusion": 2.2, "Discussion": 1.8, "Abstract": 1.6}
_ORDER = ("Contribution", "Finding", "Results", "Discussion", "Conclusion", "Abstract")
_SECTIONS = (("results", "Results"), ("discussion", "Discussion"), ("conclusion", "Conclusion"), ("abstract", "Abstract"))


@dataclass(frozen=True)
class Takeaway:
    label: str
    text: str


@dataclass(frozen=True)
class Brief:
    overview: str
    takeaways: List[Takeaway]
    numbers: List[Tuple[str, str]]
    caveats: List[str]


def _clip(text: str, limit: int = CLIP) -> str:
    t = " ".join((text or "").split())
    return t if len(t) <= limit else t[: limit - 1].rstrip() + "\u2026"


def _tokens(s: str) -> set:
    return set(re.findall(r"[a-z0-9]+", s.lower()))


def _similar(a: str, b: str) -> bool:
    x, y = _tokens(a), _tokens(b)
    if not x or not y:
        return False
    return len(x & y) / min(len(x), len(y)) >= 0.7


def _overview(a) -> str:
    sums = getattr(a, "summaries", {}) or {}
    text = sums.get(100) or (sums[min(sums)] if sums else "")
    if not text:
        return ""
    text = tidy(text)
    out, words = [], 0
    for s in split_sentences(text):
        n = len(s.split())
        if out and words + n > OVERVIEW_WORDS:
            break
        out.append(s)
        words += n
    return " ".join(out)


def _score(label: str, text: str) -> float:
    n = len(text.split())
    score = _BASE.get(label, 1.0)
    if _DIGIT.search(text):
        score += 1.0
    if _RESULT_CUE.search(text):
        score += 0.5
    if n > 45:
        score -= 0.6
    return score


def build_brief(a, max_takeaways: int = MAX_TAKEAWAYS) -> Brief:
    ki = a.key_info
    overview = _overview(a)
    seen = split_sentences(overview) if overview else []

    cands: List[Tuple[float, str, str]] = []
    for s in ki.findings or []:
        cands.append((_score("Finding", s), "Finding", s))
    for c in a.contributions or []:
        cands.append((_score("Contribution", c.text), "Contribution", c.text))
    summaries = a.section_summaries or {}
    for key, label in _SECTIONS:
        for s in split_sentences(summaries.get(key) or ""):
            cands.append((_score(label, s), label, s))

    chosen: List[Takeaway] = []
    per_label: dict = {}
    for _, label, text in sorted(cands, key=lambda c: -c[0]):
        text = tidy_sentence(text)
        n = len(text.split())
        if n < 8 or n > 70 or per_label.get(label, 0) >= MAX_PER_LABEL:
            continue
        if any(_similar(text, t) for t in seen) or any(_similar(text, c.text) for c in chosen):
            continue
        chosen.append(Takeaway(label, _clip(text)))
        per_label[label] = per_label.get(label, 0) + 1
        if len(chosen) >= max_takeaways:
            break
    chosen.sort(key=lambda t: _ORDER.index(t.label) if t.label in _ORDER else 99)

    numbers = [(_clip(n, 40), _clip(v, 30)) for n, v in (ki.metric_values or [])[:6]]
    caveats = [_clip(x) for x in (a.gaps.limitations or [])[:2]] + [_clip(x) for x in (a.gaps.future_work or [])[:1]]
    return Brief(overview, chosen, numbers, caveats)
