"""Text cleaning, sentence splitting and tokenization (no NLTK downloads needed).

Works for any space-separated language that uses Unicode letters (English, Spanish, French, German,
Portuguese, Hindi, ...). Chinese and Japanese are handled by core/cjk.py (optional jieba / fugashi tokenizers,
with built-in fallbacks); text without such characters takes exactly the same path as before.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import List

from core import cjk
from core.security import strip_control_chars

STOPWORDS = frozenset("""
a about above after again against all also am an and any are as at be because been before being below
between both but by can could did do does doing down during each few for from further had has have having
he her here hers him his how i if in into is it its itself just may me might more most must my no nor not
of off on once only or other our ours out over own same she should so some such than that the their theirs
them then there these they this those through to too under until up us very was we were what when where
which while who whom why will with would you your yours et al fig figure table using used use based
however thus therefore also within among shown show shows one two three paper study work
de la el los las un una unos unas y o en que se por con para su sus al del es son como mas pero sin sobre
entre este esta estos estas ese esa fue ser han ha lo le les nos muy tambien segun cada
le les des du et ou dans que qui pour par sur avec sans est sont ce cette ces au aux ne pas plus comme
mais ont ete etre sa ses leur leurs il elle ils elles nous vous
der die das und oder ein eine einer eines einem einen mit von zu zum zur im ist sind wird werden auf aus bei
nach fur dass nicht auch als wie sich es den dem des
os as um uma uns umas em no na nos nas dos das com sem sobre entre foi sao ser tem mais mas
""".split())

_PAGE_NO = re.compile(r"^\s*(?:page\s+)?\d{1,3}(?:\s+of\s+\d{1,3})?\s*$", re.I)      # <= 3 digits: years survive
_HEADER_WORDS = re.compile(r"(?i)\b(journal|proceedings|conference|vol\.?|volume|issn|doi|arxiv|copyright|©|preprint|"
                           r"transactions|review|letters)\b")
_PLACEHOLDER = "\u2024"
_ABBREV = re.compile(
    r"\b(et al|e\.g|i\.e|etc|fig|figs|eq|eqs|vs|cf|ref|refs|sec|no|dr|prof|mr|mrs|ms|inc|ltd|approx|resp|"
    r"sr|sra|dra|vol|pp|ed|eds)\.",
    re.I,
)
_INITIAL = re.compile(r"\b([A-Z])\.(?=\s)")
_DECIMAL = re.compile(r"(\d)\.(?=\d)")
_SPLIT = re.compile(r"(?<=[.!?\u0964])[\"')\]]*\s+(?=\S)")
_TOKEN = re.compile(r"[^\W\d_][^\W\d_\-]*(?:-[^\W\d_]+)*")


def clean_text(text: str) -> str:
    """Normalize raw extracted text while KEEPING line structure (headings need it)."""
    text = unicodedata.normalize("NFKC", strip_control_chars(text))
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00ad", "")
    text = re.sub(r"(\w)-\n\s*([^\W\d_A-Z])", r"\1\2", text)    # re-join hyphenated words split over lines
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.split("\n")]
    lines = [ln for ln in lines if not _PAGE_NO.match(ln)]
    # Drop running headers/footers: short lines repeated on many pages (3+ if they look like a header).
    norm = [re.sub(r"\d+", "#", ln.lower()) for ln in lines]
    counts = Counter(n for n in norm if n)
    keep = []
    for ln, n in zip(lines, norm):
        limit = 3 if _HEADER_WORDS.search(ln) else 4
        keep.append(not (n and len(ln) < 90 and counts[n] >= limit))
    lines = [ln for ln, k in zip(lines, keep) if k]
    out = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", out).strip()


def unwrap(text: str) -> str:
    """Join wrapped lines into flowing prose."""
    return re.sub(r"\s+", " ", text).strip()


def split_sentences(text: str) -> List[str]:
    if cjk.is_cjk_text(text):                      # Chinese / Japanese: no spaces, sentences end with \u3002 \uff01 \uff1f
        return cjk.split_sentences(text)
    text = unwrap(text)
    if not text:
        return []
    text = _ABBREV.sub(lambda m: m.group(0)[:-1] + _PLACEHOLDER, text)
    text = _INITIAL.sub(lambda m: m.group(1) + _PLACEHOLDER, text)
    text = _DECIMAL.sub(lambda m: m.group(1) + _PLACEHOLDER, text)
    merged: List[str] = []
    for part in _SPLIT.split(text):
        part = part.strip()
        if not part:
            continue
        if merged and part[0].islower():          # a lowercase start means the "." was not a sentence end
            merged[-1] += " " + part
        else:
            merged.append(part)
    return [p.replace(_PLACEHOLDER, ".") for p in merged]


def tokenize(text: str) -> List[str]:
    if cjk.has_cjk(text):
        latin = cjk._CJK.sub(" ", text)           # Latin words in the usual way, Chinese/Japanese with a tokenizer
        return [t for t in _TOKEN.findall(latin.lower()) if len(t) >= 2 and t not in STOPWORDS] + cjk.tokenize_cjk(text)
    return [t for t in _TOKEN.findall(text.lower()) if len(t) >= 2 and t not in STOPWORDS]
