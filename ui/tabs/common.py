"""Small helpers shared by several tabs."""
import streamlit as st

from core.config import LIMITS
from core.custom_summary import clamp_words
from core.feedback import FeedbackLog


def download(label: str, build, file_name: str, mime: str, key: str, log) -> None:
    """Build an export lazily; never show internals if it fails."""
    try:
        # The application intentionally exposes PDF exports only.
        if mime != "application/pdf" or not file_name.lower().endswith(".pdf"):
            return
        st.download_button(label, data=build(), file_name=file_name, mime="application/pdf", key=key, use_container_width=True)
    except Exception as exc:
        log.error("export failed: %s", type(exc).__name__)
        st.error("This file could not be created.")


def selected_summary_words(default: int = 250) -> int:
    """The summary length chosen in the Summary tab (a preset or the custom slider)."""
    choice = st.session_state.get("summary_len", default)
    if choice == "Custom":
        return clamp_words(st.session_state.get("summary_custom_words", 300))
    return int(choice) if choice in LIMITS.summary_lengths else default


def thumbs(kind: str, paper_sha: str, paper_name: str, item: str, key: str) -> None:
    """'Was this helpful?' with two clear pill buttons. Stored in this session only (see core/feedback.py)."""
    log = st.session_state.setdefault("feedback", FeedbackLog())
    current = log.current(kind, paper_sha, item)
    with st.container(key=f"feedback-{key}"):
        c_q, c_up, c_down, c_msg = st.columns([2.1, 1.35, 1.6, 2.6], vertical_alignment="center", gap="small")
        with c_q:
            if kind == "summary":
                st.markdown("**Was this summary helpful?**")
            else:
                st.markdown("**Was this answer helpful?**")
        for col, rating, label, tip in ((c_up, "up", "\U0001F44D Helpful", "This was useful"),
                                        (c_down, "down", "\U0001F44E Not helpful", "This was not useful")):
            with col:
                st.button(label, key=f"fb_{key}_{rating}", help=tip, type="primary" if current == rating else "secondary",
                          on_click=_vote, args=(kind, paper_sha, paper_name, item, rating), use_container_width=True)
        with c_msg:
            if current == "up":
                st.markdown("\u2705 **Thanks, glad it helped.**")
            elif current == "down" and kind == "summary":
                st.markdown("\U0001F4DD **Thanks, noted. Try another length or format.**")
            elif current == "down":
                st.markdown("\U0001F4DD **Thanks, noted. Check the source excerpts.**")


def _vote(kind: str, paper_sha: str, paper_name: str, item: str, rating: str) -> None:
    st.session_state.setdefault("feedback", FeedbackLog()).record(kind, paper_sha, paper_name, item, rating)
