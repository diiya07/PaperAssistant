"""Compares what the system detected with what a human would expect, for the corpus."""
from __future__ import annotations

from typing import List


def _has(items, wanted) -> bool:
    low = [i.lower() for i in items]
    return any(wanted.lower() in i for i in low)


def check(a, expect: dict) -> List[str]:
    """Return a list of human-readable failures (empty list = all expectations met)."""
    ki, bad = a.key_info, []
    if "structure" in expect and a.has_sections != expect["structure"]:
        bad.append(f"structure detected={a.has_sections}, expected {expect['structure']} (found {a.sections_found})")
    missing = set(expect.get("sections", ())) - set(a.sections_found)
    if missing:
        bad.append(f"missing sections {sorted(missing)} (found {a.sections_found})")
    if "title" in expect and not (ki.title or "").startswith(expect["title"]):
        bad.append(f"title={ki.title!r}")
    for name in expect.get("authors", ()):
        if name not in ki.authors:
            bad.append(f"author {name!r} missing (got {ki.authors})")
    if expect.get("authors_exact") and set(ki.authors) != set(expect.get("authors", ())):
        bad.append(f"authors not exact: got {ki.authors}, expected {expect.get('authors')}")
    if "year" in expect and ki.year != expect["year"]:
        bad.append(f"year={ki.year}, expected {expect['year']}")
    for d in expect.get("datasets", ()):
        if not _has(ki.datasets, d):
            bad.append(f"dataset {d!r} missing (got {ki.datasets})")
    for m in expect.get("models", ()):
        if not _has(ki.models, m):
            bad.append(f"model/method {m!r} missing (got {ki.models})")
    for m in expect.get("metrics", ()):
        if not (_has(ki.metrics, m) or _has([n for n, _ in ki.metric_values], m)):
            bad.append(f"metric {m!r} missing (got {ki.metrics} / {ki.metric_values})")
    for name, value in expect.get("metric_values", ()):
        if not any(n.lower() == name.lower() and v.startswith(value) for n, v in ki.metric_values):
            bad.append(f"metric value {name} {value} missing (got {ki.metric_values})")
    if "sample" in expect and expect["sample"].lower() not in (getattr(ki, "sample", None) or "").lower():
        bad.append(f"sample={getattr(ki, 'sample', None)!r}, expected {expect['sample']!r}")
    if "study_type" in expect and expect["study_type"].lower() not in (getattr(ki, "study_type", None) or "").lower():
        bad.append(f"study_type={getattr(ki, 'study_type', None)!r}, expected {expect['study_type']!r}")
    if expect.get("gaps") and a.gaps.source == "none":
        bad.append("no limitations / future work found")
    if expect.get("problem") and not ki.problem:
        bad.append("research problem not found")
    if not a.summaries[100] or not 40 <= len(a.summaries[100].split()) <= 125:
        bad.append(f"100-word summary has {len(a.summaries[100].split())} words")
    for needle in expect.get("not_in_text", ()):
        if needle in a.text:
            bad.append(f"extraction artefact left in text: {needle!r}")
    return bad
