"""The name shown for a paper everywhere (headings, tables, exports): the name of the file that was uploaded."""
from __future__ import annotations

import os
import re


def paper_title(paper_or_name) -> str:
    """Uploaded file name without its extension, e.g. "deep_learning_plants.pdf" -> "deep_learning_plants".

    Accepts a PaperAnalysis (anything with a .name) or a plain file name. Falls back to the full name when
    stripping the extension would leave nothing.
    """
    name = getattr(paper_or_name, "name", paper_or_name)
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    stem, ext = os.path.splitext(name)
    if stem and 1 < len(ext) <= 6 and ext[1:].isalnum():
        return stem
    return name or "Untitled paper"
