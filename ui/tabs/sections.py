"""Sections tab: structure progress bar, metadata, key findings, and section-wise summaries."""
import streamlit as st

from core.section_summaries import label, shown_sections
from core.security import badge_md, escape_markdown
from ui.components import bullets, chips, labeled, pick_paper_prompt, plain
from ui.tabs.context import TabContext


def _tick(ok: bool) -> str:
    return "\u2705" if ok else "\u26a0\ufe0f"


def render(ctx: TabContext) -> None:
    if ctx.show_all and len(ctx.analyses) > 1:
        pick_paper_prompt(ctx.analyses, "sections", "\U0001F9E9", "Choose a paper to see its sections",
                          "Sections, key information and the quality checklist are shown for one paper at a time. You are viewing all papers right now.")
        return
    a, ki = ctx.a, ctx.a.key_info

    with st.container(key="sections-page"):
        st.caption("Details & section summaries", help="Structured details and extracted section summaries for this paper.")
        # -------------------------------------------------------------- top quality bar
        if a.quality:
            with st.container(border=True, key="sections-quality"):
                q_l, q_r = st.columns([1, 1.5], vertical_alignment="center")
                passed = sum(1 for q in a.quality if q.found)
                with q_l:
                    st.markdown("##### Quality checklist")
                    st.progress(passed / len(a.quality))
                    st.caption(escape_markdown(f"{passed} / {len(a.quality)} elements detected"))
                with q_r:
                    cols = st.columns(2)
                    for idx, q in enumerate(a.quality):
                        with cols[idx % 2]:
                            st.markdown(_tick(q.found) + " **" + escape_markdown(q.label) + ":** " + escape_markdown(q.detail))

        # -------------------------------------------------------------- metadata + findings
        meta_col, find_col = st.columns([1.1, .9], gap="large")
        with meta_col, st.container(border=True, key="sections-key-info"):
            st.markdown("##### Key information")
            g1, g2 = st.columns(2, gap="medium")
            with g1:
                labeled("Title", ki.title or "Not detected")
                labeled("Authors (verify)", ", ".join(ki.authors) or "Not detected")
                labeled("Year", str(ki.year) if ki.year else "Not detected")
            with g2:
                labeled("Study type", ki.study_type or "Not detected")
                labeled("Sample", ki.sample or "Not detected")
                labeled("Reported values", "; ".join(f"{n} {v}" for n, v in ki.metric_values) or "None found")
            e1, e2, e3 = st.columns(3, gap="small")
            with e1:
                chips("Datasets", ki.datasets)
            with e2:
                chips("Models / methods", ki.models)
            with e3:
                chips("Metrics", ki.metrics)

        with find_col, st.container(border=True, key="sections-findings"):
            st.markdown("##### Problem & key findings")
            if ki.problem:
                st.markdown("**Research problem**")
                plain(ki.problem)
            if ki.findings:
                st.markdown("**Key findings**")
                bullets(ki.findings)
            if not ki.problem and not ki.findings:
                st.caption("No explicit problem statement or findings were detected.")

        # -------------------------------------------------------------- section explorer
        st.markdown("##### Section-wise summaries")
        if not a.has_sections:
            st.info("Section summaries need recognizable headings such as Introduction, Methodology, Results.")
            return
        order = shown_sections(a.section_summaries)
        for i in range(0, len(order), 2):
            cols = st.columns(2, gap="large")
            for col, canon in zip(cols, order[i:i + 2]):
                with col, st.container(border=True, key=f"section-summary-{canon}"):
                    txt = a.section_summaries.get(canon)
                    hl, hr = st.columns([3, 1], vertical_alignment="center")
                    with hl:
                        st.markdown("**" + escape_markdown(label(canon)) + "**")
                    with hr:
                        st.markdown(badge_md(["Ready" if txt else "Missing"], color="green" if txt else "gray"))
                    plain(txt) if txt else st.caption("Not identified in this paper.")
