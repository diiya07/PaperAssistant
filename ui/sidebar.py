"""Sidebar panels for managing loaded papers, history, and feedback."""
import streamlit as st

from core.config import LIMITS
from core.security import escape_markdown, safe_label


def remove_paper(sha: str) -> None:
    """Remove one paper and its per-paper session state without clearing the rest of the workspace."""
    st.session_state.analyses.pop(sha, None)
    st.session_state.qa_history.pop(sha, None)
    st.session_state.get("abstractive_summaries", {}).pop(sha, None)
    if "pack_papers" in st.session_state:
        st.session_state.pack_papers = [key for key in st.session_state.pack_papers if key != sha]
    for prefix in ("cite_title_", "cite_authors_", "cite_year_", "cite_extra_"):
        st.session_state.pop(f"{prefix}{sha}", None)
    st.session_state.pop("related_cache", None)


def manage_papers_panel(analyses: dict) -> None:
    """List loaded papers with individual remove buttons."""
    if not analyses:
        return
    with st.expander(f"Loaded papers ({len(analyses)} / {LIMITS.max_files})", expanded=True):
        for sha, paper in list(analyses.items()):
            c1, c2 = st.columns([3.5, 1], vertical_alignment="center")
            with c1:
                st.markdown("**" + escape_markdown(safe_label(paper.name, 40)) + "**")
            with c2:
                if st.button("\u2715", key=f"rm_paper_{sha}", help=f"Remove {safe_label(paper.name)}",
                             use_container_width=True):
                    remove_paper(sha)
                    st.toast("Removed paper")
                    st.rerun()


def _merge(papers, analyses: dict) -> int:
    """Add loaded papers to the session (skipping ones already there, respecting the session limit)."""
    added = 0
    for paper in papers:
        if paper.sha256 in analyses:
            continue
        if len(analyses) >= LIMITS.max_files:
            st.warning(f"Session limit reached ({LIMITS.max_files} papers). Clear the session to load more.")
            break
        analyses[paper.sha256] = paper
        added += 1
    return added


def feedback_panel() -> None:
    """Download of the thumbs up / down ratings given in this session. Shown only when there are some."""
    log = st.session_state.get("feedback")
    if not log or not len(log):
        return
    with st.expander("Session feedback"):
        counts = log.counts()
        st.caption(escape_markdown(f"{counts['up']} helpful \u2022 {counts['down']} not helpful"))


