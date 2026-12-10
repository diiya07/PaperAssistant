"""Structure checklist: which standard parts of a paper were found (abstract, method, results, ...).

This reports what the heading and text rules detected. It says nothing about how good the paper is, and a paper
without standard headings can show gaps even when the content exists.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List

from core.gaps import Gaps
from core.sections import Sections

_CITE_MARK = re.compile(r"\[\d{1,3}(?:[,\u2013\-]\s*\d{1,3})*\]")


@dataclass(frozen=True)
class CheckItem:
    key: str
    label: str
    found: bool
    detail: str


def quality_checklist(sections: Sections, gaps: Gaps, text: str = "") -> List[CheckItem]:
    found = set(sections.found)
    items: List[CheckItem] = [
        CheckItem("abstract", "Abstract", "abstract" in found,
                  "Abstract found." if "abstract" in found else "No abstract was detected."),
        CheckItem("method", "Method", "methodology" in found,
                  "Method section found." if "methodology" in found else "No method section was detected."),
        CheckItem("results", "Results", "results" in found,
                  "Results section found." if "results" in found else "No results section was detected."),
    ]
    if "limitations" in found:
        items.append(CheckItem("limitations", "Limitations", True, "Limitations section found."))
    elif gaps.limitations:
        items.append(CheckItem("limitations", "Limitations", True,
                               "Limitations are mentioned in the text (no section of their own)."))
    else:
        items.append(CheckItem("limitations", "Limitations", False, "No limitations were detected."))
    ref_body = sections.get("references")
    if len(ref_body) > 40:
        items.append(CheckItem("references", "References", True, "Reference list found."))
    elif len(_CITE_MARK.findall(text or "")) >= 3:
        items.append(CheckItem("references", "References", False,
                               "Citations like [1] appear, but no reference list was detected."))
    else:
        items.append(CheckItem("references", "References", False, "No reference list was detected."))
    return items


def checklist_summary(items: List[CheckItem]) -> str:
    return f"{sum(i.found for i in items)} of {len(items)} standard parts found"
