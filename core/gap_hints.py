"""Rule-based research-gap hints for ONE paper, to read next to the limitations the authors state themselves.

Each hint is an ABSENCE or SIZE check on the extracted text ("no ablation study was found", "one dataset"). It is a
prompt to look, not a finding: the text extraction can miss things, and a check may not suit every kind of paper.
Hints are only produced for empirical papers (experiments, method proposals, surveys of people, trials); reviews,
theory, case studies and qualitative work get none of the experiment-style checks.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence

from core.gaps import Gaps
from core.key_info import KeyInfo

MAX_HINTS = 8
SMALL_SAMPLE = 100

EMPIRICAL_TYPES = {"experimental study", "method / system proposal", "survey (questionnaire)", "randomised controlled trial"}

_STATS = re.compile(r"\bp\s*[<=>\u2264]\s*0?\.\d|confidence interval|\b95\s?%\s?ci\b|standard deviation|\bstd\b|\bsd\s*=|"
                    r"\bsignifican|t-test|anova|wilcoxon|mann-whitney|bootstrap|cross[- ]validation|k-fold|"
                    r"\bover \d+ (?:runs|seeds|trials)\b|\u00b1\s*\d", re.I)
_BASELINE = re.compile(r"\bbaselines?\b|compared (?:with|to|against)|comparison with|state[- ]of[- ]the[- ]art|"
                       r"outperform|benchmark(?:ed)? against|versus|\bvs\.?\s", re.I)
_ABLATION = re.compile(r"\bablat", re.I)
_CODE = re.compile(r"github\.com|gitlab\.com|bitbucket|zenodo|huggingface\.co|figshare|osf\.io|"
                   r"code (?:is|are|will be|has been) (?:made )?(?:publicly )?(?:available|released)|"
                   r"(?:publicly|freely|openly) available|open[- ]source|data availability|supplementary (?:material|code|data)|"
                   r"available (?:at|on|from|upon request)", re.I)
_ERRORS = re.compile(r"error analysis|failure (?:case|mode)s?|misclassif|confusion matri|qualitative (?:results|examples|analysis)|"
                     r"residual analysis|worst[- ]case examples|negative examples", re.I)
_METRIC_OTHER = ("f1", "precision", "recall", "auc", "roc", "sensitivity", "specificity", "mcc", "kappa", "map", "bleu", "rouge")
_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
          "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
          "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
          "seventy": 70, "eighty": 80, "ninety": 90}


@dataclass(frozen=True)
class GapHint:
    key: str
    text: str            # the prompt shown to the person (fixed wording)
    evidence: str        # what the rule looked at (may contain short detected values from the paper)


_MULT = {"thousand": 1000, "million": 1_000_000}


def sample_size(sample: Optional[str]) -> Optional[int]:
    """Number of participants or items from a detected phrase such as '1,240 patients', 'twelve teachers' or
    'fifty thousand reviews'. None when no number can be read."""
    if not sample:
        return None
    m = re.match(r"\s*(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(thousand|million|k)?\b", sample.lower())
    if m:
        value = float(m.group(1).replace(",", ""))
        mult = {"k": 1000}.get(m.group(2)) or _MULT.get(m.group(2) or "", 1)
        return int(value * mult)
    total, cur, seen = 0, 0, False
    for w in re.findall(r"[a-z]+", sample.lower())[:4]:
        if w in _MULT:
            total, cur, seen = total + max(cur, 1) * _MULT[w], 0, True
        elif w == "hundred":
            cur, seen = max(cur, 1) * 100, True
        elif w in _WORDS:
            cur, seen = cur + _WORDS[w], True
        else:
            break
    return total + cur if seen else None


def is_empirical(ki: KeyInfo) -> bool:
    return (ki.study_type or "").lower() in EMPIRICAL_TYPES or bool(ki.metric_values)


def find_gap_hints(text: str, ki: KeyInfo, gaps: Gaps, contributions: Sequence = ()) -> List[GapHint]:
    if not is_empirical(ki) or len(text or "") < 200:
        return []
    out: List[GapHint] = []
    study = (ki.study_type or "").lower()
    ml_like = study in {"experimental study", "method / system proposal"} and bool(ki.datasets or ki.models)
    names = " ".join(m.lower() for m in ki.metrics)

    if len(ki.datasets) == 1:
        out.append(GapHint("one_dataset", "Only one dataset was found. Results on other datasets or in real conditions are not shown.",
                           "Dataset detected: " + ki.datasets[0]))
    n = sample_size(ki.sample)
    if n is not None and n < SMALL_SAMPLE and "qualitative" not in study and "case" not in study:
        out.append(GapHint("small_sample", f"The sample is small (under {SMALL_SAMPLE}), so results may not generalise.",
                           "Sample detected: " + (ki.sample or "")))
    if "accuracy" in names and not any(k in names for k in _METRIC_OTHER):
        out.append(GapHint("narrow_metrics", "Only accuracy was found as a metric. Accuracy alone can hide weak results on rare cases; "
                           "precision, recall or F1 would show more.", "Metrics detected: " + ", ".join(ki.metrics[:6])))
    if not _STATS.search(text):
        out.append(GapHint("no_stats", "No significance test, confidence interval, standard deviation or repeated runs were found.",
                           "Searched for p-values, confidence intervals, standard deviations, cross-validation and repeated runs."))
    if ml_like and not _BASELINE.search(text):
        out.append(GapHint("no_baseline", "No comparison with baselines or earlier methods was found.",
                           "Searched for baselines, 'compared with', state of the art and outperform."))
    if ml_like and ki.models and (contributions or study == "method / system proposal") and not _ABLATION.search(text):
        out.append(GapHint("no_ablation", "No ablation study was found, so it is unclear which parts of the proposed method matter.",
                           "Searched for the word ablation."))
    if ml_like and not _ERRORS.search(text):
        out.append(GapHint("no_error_analysis", "No error analysis or failure cases were found.",
                           "Searched for error analysis, failure cases, misclassifications and confusion matrices."))
    if not _CODE.search(text):
        out.append(GapHint("no_code_data", "No statement about code or data availability was found, which affects reproducibility.",
                           "Searched for repository links and availability statements."))
    if not gaps.limitations:
        out.append(GapHint("no_limitations", "The authors do not state any limitations.",
                           "No limitations section or limitation statements were found."))
    return out[:MAX_HINTS]


def combined_gaps(limitations: Sequence[str], future_work: Sequence[str], hints: Sequence[GapHint]) -> Dict[str, list]:
    """One structure for exports: what the authors say, and what the rules suggest checking."""
    return {"stated_limitations": list(limitations), "future_work": list(future_work), "hints": list(hints)}
