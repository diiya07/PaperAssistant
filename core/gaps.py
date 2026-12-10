"""Research-gap assistance: surfaces limitations and future work the authors state."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List

from core.preprocess import split_sentences
from core.sections import Sections

_LIMIT = re.compile(
    r"\b(limitations?|limited (?:to|by|in)|shortcomings?|drawbacks?|weakness(?:es)?|constraints?|cannot|limits?|"
    r"does not (?:account|consider|handle|generali[sz]e)|did not|not able to|fails? to|restricted to|restricts?|"
    r"small sample|only (?:evaluated|tested|considered|on|one|a single|single|\d+)|lack(?:s|ed|ing)?|bias(?:ed)?|"
    r"unable to|limitaci[o\u00f3]n(?:es)?|limitad[oa]s?\b|la muestra es peque[n\u00f1]a|sesgo|\blimites?\b|"
    r"ne permettent pas|ne permet pas|limitationen?|einschr[a\u00e4]nkung\w*|begrenzt|nur eine|limita[c\u00e7][o\u00f5]es|"
    r"single (?:dataset|site|hospital|industry|farm|crop|variety|study|cent(?:er|re)|domain|language)|"
    r"(?:was|were|is|are) not (?:\w+ ){0,2}(?:blinded|measured|tested|evaluated|included|available|randomi[sz]ed|"
    r"validated|assessed)|may not generali[sz]e|self-reported|assumes?|may (?:reduce|lower|limit)|overhead)\b", re.I)
_FUTURE = re.compile(
    r"\b(future (?:\w+ )?(?:work|research|stud(?:y|ies)|trials?|investigations?|directions?|versions?|scope|efforts|"
    r"developments?|experiments?|analys[ei]s)|in the future|we (?:plan|intend|aim|will|hope) to|will "
    r"(?:explore|extend|study|test|add|investigate|study)|could be extended|can be extended|"
    r"remains? (?:an )?(?:open|unexplored|unclear)|further (?:research|investigation|study|work|studies)|"
    r"open (?:problems?|questions?|challenges?)|would be interesting|worth (?:exploring|investigating)|"
    r"should (?:\w+ )?(?:explore|investigate|include|test|evaluate|use|involve|study)|merits? further|left for future|"
    r"futuras? (?:investigaci[o\u00f3]n(?:es)?|l[i\u00ed]neas|trabajos?)|investigaciones futuras|trabajos? futuros?|"
    r"deber[i\u00ed]an? (?:incluir|explorar|investigar|analizar)|recherches? futures?|travaux futurs|"
    r"devraient|k[u\u00fc]nftige|zuk[u\u00fc]nftige|weitere forschung|sollte \w+ einbeziehen|"
    r"pesquisas? futuras?|trabalhos futuros)\b",
    re.I)
_PRIORITY = ("limitations", "future_work", "conclusion", "discussion")


@dataclass
class Gaps:
    limitations: List[str] = field(default_factory=list)
    future_work: List[str] = field(default_factory=list)
    source: str = "none"          # "stated sections" | "full text" | "none"


def _scan(sentences: List[str], gaps: Gaps, cap: int = 6, default: str = "") -> None:
    """default: 'limitations' / 'future' when the section itself says what its sentences are."""
    for s in sentences:
        if not 6 <= len(s.split()) <= 60:
            continue
        if _FUTURE.search(s):                      # a sentence mentioning future work is future work first
            target = gaps.future_work
        elif _LIMIT.search(s):
            target = gaps.limitations
        elif default == "limitations":
            target = gaps.limitations
        elif default == "future":
            target = gaps.future_work
        else:
            continue
        if s not in gaps.limitations and s not in gaps.future_work and len(target) < cap:
            target.append(s)


def find_gaps(text: str, sections: Sections) -> Gaps:
    gaps = Gaps()
    if sections.has_structure:
        for canon in _PRIORITY:
            body = sections.get(canon)
            if body:
                default = {"limitations": "limitations", "future_work": "future"}.get(canon, "")
                _scan(split_sentences(body), gaps, default=default)
        if gaps.limitations or gaps.future_work:
            gaps.source = "stated sections"
            return gaps
    body = "\n".join(b for _, b in sections.prose_items()) if sections.has_structure else text
    _scan(split_sentences(body)[-400:], gaps)      # limitations usually sit near the end
    if gaps.limitations or gaps.future_work:
        gaps.source = "full text"
    return gaps
