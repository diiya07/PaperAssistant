"""Light clean-up so a copied sentence reads well on its own. Nothing is added; only noise is removed.

Removes numeric citation markers ([12], [3-5]), author-year citations ((Smith et al., 2020)), figure/table pointers
((Fig. 2), (see Table 3)) and a leading connective ("However,", "Moreover,") that points at a sentence which is not
shown. If the clean-up would leave fewer than four words, the original sentence is kept untouched.
"""
from __future__ import annotations

import re

from core.preprocess import split_sentences

_NUM_CITE = re.compile(r"\s*\[\s*\d+(?:\s*[,\u2013\-]\s*\d+)*\s*\]")
_AUTH_CITE = re.compile(r"\s*\((?:e\.g\.,?\s*)?[A-Z][A-Za-z\u00c0-\u017f'\-]+(?:\s+et al\.?|\s+(?:and|&)\s+[A-Z][A-Za-z\u00c0-\u017f'\-]+)?,?\s+"
                        r"(?:19|20)\d{2}[a-z]?(?:\s*[;,]\s*[A-Z][^()]{0,45}?(?:19|20)\d{2}[a-z]?)*\)")
_FIG_REF = re.compile(r"\s*\((?:see\s+)?(?:Fig(?:ure)?s?\.?|Tables?|Eq(?:uation)?s?\.?|Sec(?:tion)?s?\.?|Appendix)\s*"
                      r"[\dA-Za-z][\w.,\u2013\- &]{0,20}\)", re.I)
_LEAD = re.compile(r"^(?:However|Moreover|Furthermore|Additionally|In addition|Also|Thus|Therefore|Hence|Notably|"
                   r"Finally|Besides|Meanwhile|Consequently|Nevertheless|Nonetheless),?\s+", re.I)
_SPACE_BEFORE_PUNCT = re.compile(r"\s+([,.;:!?])")
_MULTI_SPACE = re.compile(r"\s{2,}")


def tidy_sentence(s: str) -> str:
    original = " ".join((s or "").split())
    t = _NUM_CITE.sub("", original)
    t = _AUTH_CITE.sub("", t)
    t = _FIG_REF.sub("", t)
    t = _LEAD.sub("", t)
    t = _MULTI_SPACE.sub(" ", _SPACE_BEFORE_PUNCT.sub(r"\1", t)).strip()
    if t and t[0].islower():
        t = t[0].upper() + t[1:]
    return t if len(t.split()) >= 4 else original


def tidy(text: str) -> str:
    """Tidy every sentence of a summary and join them back into one paragraph."""
    sents = split_sentences(text or "")
    return " ".join(tidy_sentence(s) for s in sents) if sents else (text or "")
