"""Small notices shown above the tabs."""
import streamlit as st

from core.duplicates import find_related
from core.security import escape_markdown


def duplicate_notice(analyses: dict) -> None:
    """Warn when two loaded papers look like the same paper or two versions of it (computed on this computer)."""
    items = list(analyses.values())
    if len(items) < 2:
        return
    key = tuple(p.sha256 for p in items)
    cache = st.session_state.setdefault("related_cache", {})
    if key not in cache:
        cache.clear()
        cache[key] = find_related([(p.name, p.body_text or p.text) for p in items])
    for r in cache[key]:
        what = "look like the same paper" if r.kind == "same" else "look like two versions of one paper"
        st.warning(escape_markdown(f"{items[r.a].name} and {items[r.b].name} {what} ({round(r.similarity * 100)}% of "
                                   "their text matches). Remove one so it is not counted twice in comparisons."))
