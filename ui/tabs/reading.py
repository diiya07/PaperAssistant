"""Reading tab: distraction-free reader with section filter and summary coverage bar."""
import streamlit as st

from core.custom_summary import ensure_summary
from core.reading import build_reading_view, sections_available
from core.security import badge_md, escape_markdown, md_highlight
from ui.tabs.common import selected_summary_words
from ui.tabs.context import TabContext


def render(ctx: TabContext) -> None:
    a = ctx.a
    words = selected_summary_words()
    try:
        summary = ensure_summary(a, words)
    except Exception as exc:
        ctx.log.error("reading view summary failed: %s", type(exc).__name__)
        st.error("The reading view could not be prepared.")
        return
    if not summary:
        st.info("There is no summary to highlight for this paper.")
        return

    available = sections_available(a)
    options = [None] + [c for c, _ in available]
    labels = dict(available)

    with st.container(border=True):
        c1, c2 = st.columns([2, 3], vertical_alignment="center")
        with c1:
            only = st.selectbox("Section to read", options, key=f"reading_section_{a.sha256}",
                                format_func=lambda c: "All sections" if c is None else labels[c])
        view = build_reading_view(a, summary, only)
        with c2:
            total_sents = max(1, view.summary_sentences)
            st.markdown("**Summary highlight coverage**")
            st.progress(min(1.0, view.summary_found / total_sents))
            st.caption(escape_markdown(
                f"Your {words}-word summary sentences are shown in bold ({view.summary_found} / {view.summary_sentences} located)."
            ))

    if not view.blocks:
        st.info("No text to show for this selection.")
        return
    for block in view.blocks:
        with st.container(border=True):
            st.markdown(badge_md([block.label], color="blue"))
            for parts in block.paragraphs:
                st.markdown(md_highlight(parts))
    if view.truncated:
        st.warning("This view was shortened to keep the page fast. Pick a single section to read more of it.")
