"""Reusable UI pieces.

RULE: anything derived from an uploaded paper goes through escape_markdown()
(helpers below). Only developer-written static copy may use unsafe_allow_html.
"""
from typing import Iterable

import re

import streamlit as st

from core.paper_name import paper_title
from core.security import badge_md, escape_markdown, safe_label


def info_card(title: str, body: str) -> None:
    """Card for STATIC developer-written copy only (rendered as HTML)."""
    st.markdown(f'<div class="pa-card"><h4>{title}</h4><p>{body}</p></div>', unsafe_allow_html=True)


def static_html(html: str) -> None:
    """Render developer-written HTML (built in ui/welcome.py from constants only). Never pass paper text here."""
    st.markdown(html, unsafe_allow_html=True)


def hero() -> None:
    """Slim workspace band shown once papers are loaded. Takes NO arguments on purpose: static text only."""
    st.markdown(
        '<div class="pa-band">'
        '<div><span class="pa-eyebrow">Workspace</span><h2>Your papers, analyzed</h2>'
        '<p>Summaries, comparison, research insights, and Gemini Q&amp;A for everything you have loaded.</p></div>'
        '<div class="pa-pills">'
        '<span class="pa-pill">PDF \u00b7 DOCX \u00b7 TXT</span>'
        '<span class="pa-pill">Gemini Q&amp;A</span>'
        '</div></div>',
        unsafe_allow_html=True,
    )


def plain(text: str) -> None:
    """Render untrusted text literally."""
    st.markdown(escape_markdown(text))


def bullets(items: Iterable[str]) -> None:
    for item in items:
        st.markdown("- " + escape_markdown(item))


def labeled(label: str, value: str) -> None:
    """Bold label + value. Both are escaped, so neither can inject markup."""
    st.markdown("**" + escape_markdown(label) + ":** " + escape_markdown(value))


def error_lines(messages: Iterable[str]) -> None:
    for m in messages:
        st.error(escape_markdown(m))


def plain_paragraphs(text: str) -> None:
    """Render untrusted multi-paragraph text literally, keeping paragraph breaks."""
    for para in re.split(r"\n\s*\n", text or ""):
        if para.strip():
            plain(para)


def chips(label: str, items) -> None:
    """Bold label + one badge per item (all escaped)."""
    st.markdown("**" + escape_markdown(label) + "**")
    if items:
        st.markdown(badge_md(items))
    else:
        st.caption("None found.")


def _pick_paper(sha: str) -> None:
    """Button callback: point the 'View paper' menu at one paper (runs before the menu is drawn on the next rerun)."""
    st.session_state["workspace_paper_sel"] = sha


def pick_paper_prompt(analyses: dict, prefix: str, icon: str, title: str, body: str) -> None:
    """Friendly empty state for tabs that show ONE paper while 'All papers' is selected.

    icon / title / body are developer-written constants. Paper names only appear as button labels (safe_label)."""
    with st.container(border=True, key=f"pick-{prefix}"):
        st.markdown(
            f'<div class="pa-empty"><div class="pa-empty-ico">{icon}</div><h3>{title}</h3><p>{body}</p>'
            '<div class="pa-empty-label">Choose a paper to continue</div></div>',
            unsafe_allow_html=True,
        )
        shas = list(analyses)
        width = 2 if len(shas) <= 4 else 3
        for start in range(0, len(shas), width):
            cols = st.columns(width, gap="medium")
            for col, sha in zip(cols, shas[start:start + width]):
                with col:
                    st.button("\U0001F4C4  " + safe_label(paper_title(analyses[sha]), 56), key=f"pick_{prefix}_{sha}",
                              on_click=_pick_paper, args=(sha,), use_container_width=True)
        st.caption("You can also switch papers any time with the \u201cView paper\u201d menu at the top.")
