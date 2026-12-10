"""Compare 2-5 analysed papers. Pure Python + scikit-learn, no LLM, no network."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from core.config import LIMITS
from core.paper_name import paper_title
from core.pipeline import PaperAnalysis
from core.preprocess import tokenize

MIN_PAPERS = 2


@dataclass
class Overlap:
    shared_all: List[str] = field(default_factory=list)
    partial: List[Tuple[str, List[int]]] = field(default_factory=list)   # in some, not all
    unique: List[List[str]] = field(default_factory=list)                # per paper


@dataclass
class Comparison:
    labels: List[str]
    names: List[str]
    overview: List[Dict[str, str]]
    details: List[Dict[str, object]]
    similarity: List[List[float]]
    most_similar: Tuple[int, int, float]
    overlap: Dict[str, Overlap]
    shared_terms: List[str]
    distinct_terms: List[List[str]]
    metric_rows: List[Dict[str, str]]
    opportunities: List[str]
    future_work: List[Tuple[int, str]]
    key_differences: List[str] = field(default_factory=list)    # facts that make the papers hard or easy to compare
    metric_notes: List[str] = field(default_factory=list)       # exact gap per shared metric, with a comparability caveat


def similarity_band(v: float) -> str:
    return "high" if v >= 0.5 else "moderate" if v >= 0.25 else "low"


def _key(s: str) -> str:
    return re.sub(r"[\s\-_]", "", s.lower())


def _overlap(per_paper: Sequence[Sequence[str]]) -> Overlap:
    keysets = [{_key(x) for x in items} for items in per_paper]
    display: Dict[str, str] = {}
    for items in per_paper:
        for x in items:
            display.setdefault(_key(x), x)
    n = len(per_paper)
    every = set.intersection(*keysets) if keysets else set()
    ov = Overlap(shared_all=sorted(display[k] for k in every))
    for k in sorted({k for ks in keysets for k in ks} - every):
        owners = [i for i, ks in enumerate(keysets) if k in ks]
        if len(owners) >= 2:
            ov.partial.append((display[k], owners))
    for i, ks in enumerate(keysets):
        others = set().union(*(keysets[j] for j in range(n) if j != i))
        ov.unique.append(sorted(display[k] for k in ks - others))
    return ov


def _metric_key(name: str) -> str:
    return re.sub(r"(score|[\s\-_])", "", name.lower())


def _metric_rows(papers: Sequence[PaperAnalysis], labels: List[str]) -> List[Dict[str, str]]:
    """One row per metric that at least one selected paper reports, so the rows change with the papers chosen.
    A paper that reports a metric more than once shows every distinct value (first one is its headline value)."""
    per_paper: List[Dict[str, List[str]]] = []
    display: Dict[str, str] = {}
    for p in papers:
        vals: Dict[str, List[str]] = {}
        for name, value in p.key_info.metric_values:
            k = _metric_key(name)
            display.setdefault(k, name)
            if value not in vals.setdefault(k, []):
                vals[k].append(value)
        per_paper.append(vals)
    keys = sorted({k for v in per_paper for k in v}, key=lambda k: -sum(k in v for v in per_paper))
    return [{"Metric": display[k], **{lab: " / ".join(v[k]) if k in v else "\u2014" for lab, v in zip(labels, per_paper)}}
            for k in keys[:10]]


def _dedupe_terms(terms: Sequence[str], limit: int = 8) -> List[str]:
    """Prefer a phrase over the single words inside it ("neural network", not also "neural" and "network")."""
    phrases = [t for t in terms if " " in t]
    covered = {w for t in phrases for w in t.split()}
    out: List[str] = []
    for t in terms:
        if " " not in t and t in covered:
            continue
        if any(t != o and t in o.split() for o in out):
            continue
        out.append(t)
    return out[:limit]


def _terms(papers: Sequence[PaperAnalysis]) -> Tuple[np.ndarray, List[str], List[List[str]]]:
    # Include short phrases as well as single terms so overlap reflects terms such as
    # "neural network" and "clinical trial" instead of rewarding isolated common words.
    vec = TfidfVectorizer(tokenizer=tokenize, lowercase=False, token_pattern=None,
                          ngram_range=(1, 2), sublinear_tf=True, max_features=10000)
    try:
        X = vec.fit_transform(p.body_text or p.text for p in papers)
    except ValueError:
        n = len(papers)
        return np.eye(n), [], [[] for _ in papers]
    sim = (X @ X.T).toarray()
    terms = np.array(vec.get_feature_names_out())
    dense = X.toarray()
    present = (dense > 0).all(axis=0)
    shared = []
    if present.any():
        score = np.where(present, dense.min(axis=0), 0)
        shared = _dedupe_terms([t for t in terms[np.argsort(-score)[:16]] if len(t) >= 4])
    distinct = []
    for i in range(len(papers)):
        others = np.delete(dense, i, axis=0).max(axis=0)
        diff = dense[i] - others
        idx = np.argsort(-diff)[:20]
        distinct.append(_dedupe_terms([t for t, d in zip(terms[idx], diff[idx]) if d > 0 and len(t) >= 4]))
    return sim, shared, distinct


_NUM = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*(%?)")


def _headline(value: str):
    m = _NUM.match(value or "")
    return (float(m.group(1)), m.group(2)) if m else None


def _fmt(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def _metric_notes(papers: Sequence[PaperAnalysis], labels: List[str]) -> List[str]:
    """For every metric that two or more papers report in the same unit: who is highest, who is lowest and by how much.
    The wording stays neutral ("higher", not "better"), because for errors and losses lower is better."""
    display: Dict[str, str] = {}
    head: Dict[str, Dict[int, tuple]] = {}
    for i, p in enumerate(papers):
        for name, value in p.key_info.metric_values:
            k = _metric_key(name)
            display.setdefault(k, name)
            h = _headline(value)
            if h and i not in head.setdefault(k, {}):
                head[k][i] = (h[0], h[1], value)
    datasets = [{_key(d) for d in p.key_info.datasets} for p in papers]
    notes: List[str] = []
    for k, by in head.items():
        for unit in ("%", ""):
            group = {i: v for i, v in by.items() if v[1] == unit}
            if len(group) < 2:
                continue
            order = sorted(group, key=lambda i: -group[i][0])
            hi, lo = order[0], order[-1]
            gap = group[hi][0] - group[lo][0]
            if gap == 0:
                note = f"{display[k]}: identical headline value ({group[hi][2]}) in " + ", ".join(labels[i] for i in order) + "."
            else:
                gap_txt = f"{_fmt(gap)} percentage points" if unit == "%" else _fmt(gap)
                note = (f"{display[k]}: {labels[hi]} is highest ({group[hi][2]}) and {labels[lo]} lowest "
                        f"({group[lo][2]}); gap {gap_txt}.")
            common = set.intersection(*(datasets[i] for i in group)) if all(datasets[i] for i in group) else set()
            if common:
                shown = [d for d in papers[next(iter(group))].key_info.datasets if _key(d) in common][:2]
                note += f" Same dataset reported ({', '.join(shown)}); confirm the split and protocol match."
            else:
                note += " No shared dataset was detected, so treat this as indicative only."
            notes.append(note)
    return notes[:8]


_SINGULAR = {"Datasets": "dataset", "Models / algorithms": "model or algorithm", "Metrics": "metric"}


def _key_differences(papers: Sequence[PaperAnalysis], labels: List[str], ov: Dict[str, "Overlap"],
                     best: Tuple[int, int, float]) -> List[str]:
    """Plain facts about how the selected papers differ in design, size, date and shared ground."""
    out: List[str] = []
    i, j, v = best
    out.append(f"Closest pair: {labels[i]} and {labels[j]} ({v:.0%} vocabulary overlap, {similarity_band(v)}).")
    types = {k: p.key_info.study_type for k, p in enumerate(papers) if p.key_info.study_type}
    if len(set(types.values())) > 1:
        out.append("Study designs differ: " + "; ".join(f"{labels[k]} is {t}" for k, t in types.items()) + ".")
    elif len(types) > 1:
        out.append(f"All papers with a stated design use the same one ({next(iter(types.values()))}).")
    samples = {k: p.key_info.sample for k, p in enumerate(papers) if p.key_info.sample}
    if len(samples) >= 2:
        out.append("Samples: " + "; ".join(f"{labels[k]}: {t}" for k, t in samples.items()) + ".")
    years = {k: p.key_info.year for k, p in enumerate(papers) if p.key_info.year}
    if len(years) >= 2 and max(years.values()) - min(years.values()) >= 3:
        out.append(f"Dated {min(years.values())} to {max(years.values())} "
                   f"({max(years.values()) - min(years.values())} years apart): "
                   + ", ".join(f"{labels[k]} ({y})" for k, y in sorted(years.items(), key=lambda t: t[1])) + ".")
    for aspect, o in ov.items():
        have = [k for k, p in enumerate(papers) if getattr(p.key_info, {"Datasets": "datasets", "Models / algorithms": "models", "Metrics": "metrics"}[aspect])]
        if len(have) < 2:
            continue
        if o.shared_all:
            out.append(f"{aspect} used by every paper: {', '.join(o.shared_all[:4])}.")
        elif o.partial or any(o.unique):
            out.append(f"No {_SINGULAR[aspect]} is common to all papers" +
                       (f"; {o.partial[0][0]} is shared by {', '.join(labels[k] for k in o.partial[0][1])}." if o.partial else "."))
    return out[:8]


RELATED = 0.3          # similarity above which two papers are treated as the same topic area


def _opportunities(papers: Sequence[PaperAnalysis], labels: List[str], sim: np.ndarray) -> List[str]:
    """Rule-based prompts. Only generated for pairs on a related topic, so unrelated
    papers (e.g. vision vs text) never produce nonsense like 'test ResNet on movie reviews'."""
    out: List[str] = []
    n = len(papers)
    for i in range(n):
        for j in range(i + 1, n):
            ki, kj = papers[i].key_info, papers[j].key_info
            d_i, d_j = {_key(d) for d in ki.datasets}, {_key(d) for d in kj.datasets}
            shared_d = [d for d in ki.datasets if _key(d) in d_j]
            if sim[i][j] < RELATED and not shared_d:
                continue
            m_i, m_j = {_key(m) for m in ki.models}, {_key(m) for m in kj.models}
            only_i = [m for m in ki.models if _key(m) not in m_j]
            only_j = [m for m in kj.models if _key(m) not in m_i]
            if shared_d and only_i and only_j:
                out.append(f"{labels[i]} uses {only_i[0]} and {labels[j]} uses {only_j[0]} on the same "
                           f"dataset ({shared_d[0]}). A controlled head-to-head comparison under identical "
                           "settings could show which performs better.")
            for a, b, models_a, ds_b, ds_a in ((i, j, only_i, kj.datasets, d_i), (j, i, only_j, ki.datasets, d_j)):
                new_ds = [d for d in ds_b if _key(d) not in ds_a]
                if models_a and new_ds:
                    out.append(f"{models_a[0]} ({labels[a]}) is not reported in {labels[b]}. Testing it on "
                               f"{new_ds[0]} (used in {labels[b]}) could extend both studies.")
            mi = {_metric_key(x): x for x, _ in ki.metric_values}
            mj = {_metric_key(x): x for x, _ in kj.metric_values}
            for k in sorted(set(mi) - set(mj)):
                out.append(f"{labels[j]} does not report {mi[k]}, which {labels[i]} reports. "
                           "Reporting it would make the results easier to compare.")
            for k in sorted(set(mj) - set(mi)):
                out.append(f"{labels[i]} does not report {mj[k]}, which {labels[j]} reports. "
                           "Reporting it would make the results easier to compare.")
    seen, uniq = set(), []
    for line in out:
        if line not in seen:
            seen.add(line)
            uniq.append(line)
    return uniq[:6]


def _paper_labels(papers: Sequence[PaperAnalysis]) -> List[str]:
    raw = [paper_title(p) for p in papers]
    short = [r if len(r) <= 48 else r[:45].rstrip() + "..." for r in raw]
    counts: Dict[str, int] = {}
    for s in short:
        counts[s] = counts.get(s, 0) + 1
    seen: Dict[str, int] = {}
    out: List[str] = []
    for s, p in zip(short, papers):
        if counts[s] > 1:
            cand = f"{s} ({p.name})"
            if cand in seen:
                seen[cand] += 1
                cand = f"{cand} #{seen[cand]}"
            else:
                seen[cand] = 1
            out.append(cand)
        else:
            out.append(s)
    return out


def compare_papers(papers: Sequence[PaperAnalysis]) -> Comparison:
    if not MIN_PAPERS <= len(papers) <= LIMITS.max_files:
        raise ValueError(f"Select between {MIN_PAPERS} and {LIMITS.max_files} papers to compare.")
    labels = _paper_labels(papers)
    sim, shared_terms, distinct = _terms(papers)
    n = len(papers)
    pairs = [(i, j, float(sim[i][j])) for i in range(n) for j in range(i + 1, n)]
    best = max(pairs, key=lambda t: t[2])

    ov = {
        "Datasets": _overlap([p.key_info.datasets for p in papers]),
        "Models / algorithms": _overlap([p.key_info.models for p in papers]),
        "Metrics": _overlap([p.key_info.metrics for p in papers]),
    }

    def row(aspect: str, fn) -> Dict[str, str]:
        return {"Aspect": aspect, **{lab: fn(p) or "\u2014" for lab, p in zip(labels, papers)}}

    overview = [
        row("Title", lambda p: paper_title(p)),
        row("Authors", lambda p: ", ".join(p.key_info.authors)),
        row("Year", lambda p: str(p.key_info.year) if p.key_info.year else ""),
        row("Study type", lambda p: p.key_info.study_type or ""),
        row("Sample", lambda p: p.key_info.sample or ""),
        row("Length (words)", lambda p: f"{p.word_count:,}"),
        row("Datasets", lambda p: ", ".join(p.key_info.datasets)),
        row("Models / algorithms", lambda p: ", ".join(p.key_info.models)),
        row("Metrics", lambda p: ", ".join(p.key_info.metrics)),
    ]
    # Aspects follow the papers: a row that is empty for every selected paper is not shown
    # (e.g. no "Sample" row when none of the papers states one). The title row always stays.
    overview = [r for i, r in enumerate(overview)
                if i == 0 or any(r[lab] != "\u2014" for lab in labels)]
    details = [{"problem": p.key_info.problem, "findings": p.key_info.findings,
                "limitations": p.gaps.limitations[:2]} for p in papers]
    future = [(i, s) for i, p in enumerate(papers) for s in p.gaps.future_work[:2]]

    return Comparison(
        labels=labels, names=[p.name for p in papers], overview=overview, details=details,
        similarity=[[float(sim[i][j]) for j in range(n)] for i in range(n)],
        most_similar=best, overlap=ov, shared_terms=shared_terms, distinct_terms=distinct,
        metric_rows=_metric_rows(papers, labels), opportunities=_opportunities(papers, labels, sim),
        future_work=future,
        key_differences=_key_differences(papers, labels, ov, best),
        metric_notes=_metric_notes(papers, labels),
    )
