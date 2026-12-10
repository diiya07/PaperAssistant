"""Extractive summarization: TF-IDF + TextRank (PageRank) with cue/section boosts.

No LLM and no network. Every output sentence is copied from the paper.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from core.config import LIMITS
from core.cjk import has_cjk, word_count
from core.preprocess import tokenize

SECTION_BONUS = {"abstract": 1.0, "conclusion": 0.8, "results": 0.5, "introduction": 0.3, "discussion": 0.3}
_CUE = re.compile(
    r"\b(we (?:propose|present|introduce|show|find|found|demonstrate|conclude|develop)"
    r"|this (?:paper|study|work|research|article)"
    r"|results? (?:show|indicate|demonstrate|suggest)|outperform\w*|achiev\w+|in conclusion"
    r"|significant\w*|novel|our (?:approach|method|model|system|framework))\b", re.I)
# Sentences that talk about the paper's layout say nothing about its content.
_META = re.compile(r"\b(the (?:rest|remainder) of (?:this|the) (?:paper|article|work)|(?:this|the) (?:paper|article) is "
                   r"(?:organi[sz]ed|structured)|in (?:this|the next|the following) section|section \d|we will (?:discuss|describe|show)"
                   r"|is described in|are described in|as follows:?$|outline of)\b", re.I)
# A sentence that opens with a bare pronoun refers to something that is not in the summary.
_DANGLING = re.compile(r"^(?:it|they|this|these|those|such|its|their|he|she)\b(?!\s+(?:paper|study|work|research|article|"
                       r"thesis|approach|method|model|system|framework|review|analysis|trial|survey|report))", re.I)
_QUANT = re.compile(r"\d+(?:\.\d+)?\s*%|\bp\s*[<=>]\s*0?\.\d+|\b\d+\.\d+\b|\b(?:improv|reduc|increas|outperform|higher|lower)\w*\b.{0,40}\d")
KEY_SECTIONS = ("abstract", "results", "methodology", "conclusion")   # a summary should touch these when it has room
MMR_LAMBDA = 0.35                                                       # how strongly similarity to chosen sentences counts
_CAPTION = re.compile(r"^(fig(?:ure)?s?|table|algorithm|equation)\b\.?\s*\d", re.I)
REDUNDANCY = 0.55


@dataclass(frozen=True)
class Sentence:
    text: str
    section: str = "body"


@dataclass
class Ranked:
    sentences: List[Sentence]
    words: List[int]
    scores: np.ndarray
    sim: np.ndarray


def _usable(s: str) -> bool:
    n = word_count(s)
    if n < 7 or n > 70:
        return False
    if sum(c.isalpha() for c in s) / len(s) < 0.6 or _CAPTION.match(s):
        return False
    low = s.lower()
    if "http" in low or "www." in low or "doi:" in low:
        return False
    return len(re.findall(r"\[\d+(?:[,\u2013\-]\s*\d+)*\]", s)) <= 4


def pagerank(weights: np.ndarray, alpha: float = 0.85, iters: int = 100, tol: float = 1e-8) -> np.ndarray:
    """PageRank by power iteration on a dense weight matrix (same maths as networkx.pagerank).

    Plain NumPy keeps memory at one n x n array. Building a graph object with millions of
    edges instead used ~2 GB and 16 s for a 2,500-sentence paper (a denial-of-service risk).
    """
    n = weights.shape[0]
    if n == 0:
        return np.zeros(0)
    row = weights.sum(axis=1, keepdims=True)
    P = np.where(row > 0, weights / np.where(row > 0, row, 1.0), 1.0 / n)   # dangling rows: uniform
    r = np.full(n, 1.0 / n)
    for _ in range(iters):
        nxt = alpha * (r @ P) + (1.0 - alpha) / n
        done = np.abs(nxt - r).sum() < tol
        r = nxt
        if done:
            break
    return r


def _norm(a: np.ndarray) -> np.ndarray:
    m = a.max() if a.size else 0
    return a / m if m > 0 else np.zeros_like(a, dtype=float)


def rank_sentences(sentences: List[Sentence]) -> Ranked:
    usable = [s for s in sentences if _usable(s.text)]
    on_topic = [s for s in usable if not _META.search(s.text)]      # "The rest of this paper..." is never a summary line
    if len(on_topic) >= 2:
        usable = on_topic
    empty = Ranked([], [], np.zeros(0), np.zeros((0, 0)))
    if len(usable) < 2:
        return Ranked(usable, [word_count(s.text) for s in usable],
                      np.ones(len(usable)), np.zeros((len(usable), len(usable))))
    vec = TfidfVectorizer(tokenizer=tokenize, lowercase=False, token_pattern=None,
                          ngram_range=(1, 2), sublinear_tf=True)
    try:
        X = vec.fit_transform(s.text for s in usable)
    except ValueError:                    # empty vocabulary
        return Ranked(usable, [word_count(s.text) for s in usable],
                      np.ones(len(usable)), np.zeros((len(usable), len(usable))))
    cap = LIMITS.max_candidate_sentences
    if len(usable) > cap:                 # keep the most term-rich sentences
        keep = np.sort(np.argsort(-np.asarray(X.sum(axis=1)).ravel())[:cap])
        usable = [usable[i] for i in keep]
        X = X[keep]
    sim = (X @ X.T).toarray()
    np.fill_diagonal(sim, 0.0)
    pr_arr = pagerank(np.where(sim >= 0.05, sim, 0.0))
    tf = np.asarray(X.sum(axis=1)).ravel()
    boost = np.array([
        0.5 * min(1.0, len(_CUE.findall(s.text)) / 2) + 0.5 * SECTION_BONUS.get(s.section, 0.0)
        for s in usable
    ])
    # Concrete outcomes (numbers, comparisons) in the sections that report them make a sentence more informative.
    quant = np.array([1.0 if s.section in ("results", "abstract", "conclusion", "discussion") and _QUANT.search(s.text)
                      else 0.0 for s in usable])
    scores = 0.45 * _norm(pr_arr) + 0.2 * _norm(tf) + 0.25 * boost + 0.1 * quant
    # Penalties: layout sentences ("The rest of this paper...") and sentences that open with a dangling pronoun.
    penalty = np.array([0.6 if _META.search(s.text) else 0.25 if _DANGLING.match(s.text) else 0.0 for s in usable])
    scores = scores * (1.0 - penalty)
    return Ranked(usable, [word_count(s.text) for s in usable], scores, sim)


def select(ranked: Ranked, target_words: int) -> str:
    """Pick sentences up to ~target_words: first one strong sentence from each key section (so the summary covers the
    problem, method, result and conclusion), then the highest-scoring sentences that add something new (MMR: score minus
    similarity to what is already chosen). Near-duplicates are skipped. Sentences are shown in document order."""
    n = len(ranked.sentences)
    if n == 0:
        return ""
    if sum(ranked.words) <= target_words:
        return " ".join(s.text for s in ranked.sentences)
    cap, chosen, total = int(target_words * 1.1), [], 0

    def fits(i: int) -> bool:
        return total + ranked.words[i] <= cap and not any(ranked.sim[i, j] > REDUNDANCY for j in chosen)

    if target_words >= 80:                                        # too little room for coverage below this
        seeds = []
        for sec in KEY_SECTIONS:
            idx = [i for i in range(n) if ranked.sentences[i].section == sec and ranked.words[i] <= target_words * 0.4]
            if idx:
                seeds.append(max(idx, key=lambda i: float(ranked.scores[i])))
        for i in sorted(seeds, key=lambda i: -float(ranked.scores[i])):
            if total < target_words * 0.7 and fits(i):
                chosen.append(int(i))
                total += ranked.words[i]
    while total < target_words * 0.95:
        taken = set(chosen)
        best, best_val = -1, -1e9
        for i in range(n):
            if i in taken or not fits(i):
                continue
            red = max((float(ranked.sim[i, j]) for j in chosen), default=0.0)
            val = float(ranked.scores[i]) - MMR_LAMBDA * red
            if val > best_val:
                best, best_val = i, val
        if best < 0:
            break
        chosen.append(best)
        total += ranked.words[best]
    if not chosen:                        # every sentence longer than the budget
        best = ranked.sentences[int(np.argmax(ranked.scores))].text
        if has_cjk(best):                 # no spaces: about two characters per word
            return best[: target_words * 2] + "\u2026"
        return " ".join(best.split()[:target_words]) + "\u2026"
    return " ".join(ranked.sentences[i].text for i in sorted(chosen))


def summarize(sentences: List[Sentence], target_words: int) -> str:
    return select(rank_sentences(sentences), target_words)
