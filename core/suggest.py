"""Question suggestions for the Ask tab, made on this computer from what the analysis found in the paper.

Names taken from the paper (dataset, model, metric) are shortened and reduced to plain characters before they are put into a
question, and questions already asked are left out. The person chooses whether to send a question; nothing is sent here.
"""
from __future__ import annotations

import re
from typing import List, Sequence

from core.pipeline import PaperAnalysis

MAX_SUGGESTIONS = 6
_PLAIN = re.compile(r"[^\w .\-+/()]", re.U)


def _name(text: str, limit: int = 40) -> str:
    return re.sub(r"\s+", " ", _PLAIN.sub("", text or "")).strip()[:limit]


def suggest_questions(a: PaperAnalysis, asked: Sequence[str] = ()) -> List[str]:
    ki = a.key_info
    pool: List[str] = ["What problem does this paper address?"]
    if a.contributions:
        pool.append("What are the main contributions of this paper?")
    if ki.datasets and _name(ki.datasets[0]):
        pool.append(f"How was the {_name(ki.datasets[0])} dataset used?")
    else:
        pool.append("Which dataset and models were used?")
    if ki.models and _name(ki.models[0]):
        pool.append(f"Why did the authors use {_name(ki.models[0])}?")
    if ki.metrics and _name(ki.metrics[0]):
        pool.append(f"What do the {_name(ki.metrics[0])} results mean?")
    else:
        pool.append("What are the main results?")
    if a.gaps.limitations:
        pool.append("What limitations do the authors mention?")
    elif a.gap_hints:
        pool.append("Does the paper discuss any limitations?")
    if a.gaps.future_work:
        pool.append("What future work do the authors suggest?")
    pool += ["How does the method compare with earlier work?", "What would be a good follow-up study?"]
    seen = {re.sub(r"\W+", " ", q).strip().lower() for q in asked}
    out: List[str] = []
    for q in pool:
        key = re.sub(r"\W+", " ", q).strip().lower()
        if key not in seen and q not in out:
            out.append(q)
    return out[:MAX_SUGGESTIONS]
