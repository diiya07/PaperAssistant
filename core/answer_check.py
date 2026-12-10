"""Answer check: which statements of a Gemini answer have support in the excerpts the model was shown.

This runs on the computer with no AI. For each sentence of the answer it measures how many of its content words appear in
the best-matching excerpt, whether every number it mentions appears in the excerpts, and whether every quoted phrase
appears word for word. It can tell that a statement has NO support in the shown excerpts (a sign the model added something).
It cannot tell that a statement is true, so "supported" means "the words are there", not "correct".
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Sequence

from core.preprocess import split_sentences, tokenize

SUPPORTED, WEAK, UNSUPPORTED, SKIPPED = "supported", "weak", "unsupported", "n/a"
SUPPORT_MIN = 0.6
WEAK_MIN = 0.3
MIN_WORDS = 4
MAX_SENTENCES = 40
_MARK = re.compile(r"\s*\[\d{1,2}\]")
_NUMBER = re.compile(r"(?<![\w.\-])\d+(?:[.,]\d+)*(?:\s?%)?")
_QUOTE = re.compile(r"[\"\u201c]([^\"\u201d]{8,200})[\"\u201d]")
_NO_ANSWER = re.compile(r"do(?:es)? not (?:answer|contain|say)|not answered|cannot be answered|no information", re.I)


@dataclass(frozen=True)
class SentenceCheck:
    text: str
    level: str                       # supported | weak | unsupported | n/a
    overlap: float                   # share of content words found in the best excerpt (0 to 1)
    best_excerpt: int                # 1-based number of that excerpt, 0 if none
    missing_numbers: List[str]       # numbers in the sentence that appear in no excerpt
    missing_quotes: List[str]        # quoted phrases that appear in no excerpt


@dataclass(frozen=True)
class AnswerCheck:
    sentences: List[SentenceCheck]
    supported: int
    flagged: int                     # weak or unsupported
    total: int                       # checked sentences (n/a ones are not counted)

    @property
    def summary(self) -> str:
        if not self.total:
            return "Nothing to check."
        if not self.flagged:
            return f"All {self.total} statement(s) have matching words in the excerpts."
        return f"{self.flagged} of {self.total} statement(s) have little or no matching text in the excerpts."


def _norm_number(s: str) -> str:
    return re.sub(r"[\s,]", "", s).rstrip("%") if "%" in s or "," in s else s.strip()


def _norm_text(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip().lower()


def check_answer(answer: str, excerpts: Sequence[str]) -> AnswerCheck:
    excerpts = [e for e in (excerpts or []) if isinstance(e, str)]
    ex_tokens = [set(tokenize(e)) for e in excerpts]
    ex_text = " ".join(_norm_text(e) for e in excerpts)
    ex_numbers = {_norm_number(n) for e in excerpts for n in _NUMBER.findall(e)}
    out: List[SentenceCheck] = []
    for sent in split_sentences(_MARK.sub("", answer or ""))[:MAX_SENTENCES]:
        tokens = set(tokenize(sent))
        specific = bool(_NUMBER.search(sent) or _QUOTE.search(sent))      # numbers and quotes are always worth checking
        if (len(tokens) < MIN_WORDS and not specific) or not tokens or _NO_ANSWER.search(sent):
            out.append(SentenceCheck(sent, SKIPPED, 0.0, 0, [], []))
            continue
        overlaps = [len(tokens & t) / len(tokens) for t in ex_tokens] or [0.0]
        best = max(range(len(overlaps)), key=lambda i: overlaps[i])
        missing_n = sorted({n.strip() for n in _NUMBER.findall(sent) if _norm_number(n) not in ex_numbers})
        missing_q = [q for q in _QUOTE.findall(sent) if _norm_text(q) not in ex_text]
        score = overlaps[best]
        level = SUPPORTED if score >= SUPPORT_MIN else WEAK if score >= WEAK_MIN else UNSUPPORTED
        if level == SUPPORTED and (missing_n or missing_q):
            level = WEAK                                           # the words match but a number or quote does not
        out.append(SentenceCheck(sent, level, round(score, 2), best + 1 if score > 0 else 0, missing_n[:5], missing_q[:3]))
    checked = [s for s in out if s.level != SKIPPED]
    return AnswerCheck(out, sum(s.level == SUPPORTED for s in checked), sum(s.level in (WEAK, UNSUPPORTED) for s in checked), len(checked))
