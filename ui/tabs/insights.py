"""Research-focused insights: study profile, findings, limitations and paper structure."""
import streamlit as st

from core.export import build_selected_pdf
from core.security import escape_markdown, safe_filename
from ui.components import bullets, labeled, pick_paper_prompt
from ui.tabs.common import download
from ui.tabs.context import TabContext


def _show_list(title: str, items: list[str], empty: str) -> None:
    st.markdown("#### " + escape_markdown(title))
    if items:
        bullets(items)
    else:
        st.caption(escape_markdown(empty))


def render(ctx: TabContext) -> None:
    if ctx.show_all and len(ctx.analyses) > 1:
        pick_paper_prompt(
            ctx.analyses, "insights", "📊", "Choose a paper to see its insights",
            "Study profile, findings, limitations and paper structure are shown one paper at a time.",
        )
        return

    a, ki = ctx.a, ctx.a.key_info
    gaps = a.gaps
    insights = a.insights

    with st.container(key="insights-page"):
        st.markdown("### Research insights")
        st.caption("A research-focused overview of the selected paper")

        # At-a-glance metrics
        m1, m2, m3 = st.columns(3, gap="medium")
        m1.metric("Word count", f"{a.word_count:,}")
        m2.metric("Estimated reading time", f"{insights.reading_minutes} min")
        m3.metric("Sections detected", len(insights.section_words or {}))

        # Study profile
        with st.container(border=True, key="insights-study-profile"):
            st.markdown("#### Study profile")
            c1, c2 = st.columns(2, gap="large")
            with c1:
                labeled("Study type", ki.study_type or "Not identified")
                labeled("Sample / participants", ki.sample or "Not reported")
                labeled("Research problem", ki.problem or "Not clearly identified")
            with c2:
                labeled("Methods / models", ", ".join(ki.models) or "Not identified")
                labeled("Datasets", ", ".join(ki.datasets) or "Not reported")
                labeled("Evaluation metrics", ", ".join(ki.metrics) or "Not reported")

        # Findings and implications
        left, right = st.columns(2, gap="large")
        with left, st.container(border=True, key="insights-findings"):
            _show_list("Key findings", ki.findings, "No explicit findings were extracted from this paper.")
        with right, st.container(border=True, key="insights-implications"):
            _show_list("Future research directions", gaps.future_work,
                       "The paper does not clearly state future research directions.")

        # Limitations and research gaps
        with st.container(border=True, key="insights-limitations"):
            st.markdown("#### Limitations and areas to investigate")
            if gaps.limitations:
                st.markdown("**Limitations reported in the paper**")
                bullets(gaps.limitations)
            else:
                st.caption("No explicit limitations were detected in the paper.")

        # Paper structure
        if insights.section_words:
            with st.container(border=True, key="insights-structure"):
                st.markdown("#### Paper structure")
                st.caption("Approximate word distribution across detected sections")
                st.bar_chart(insights.section_words, horizontal=True)

        # Download a PDF containing the same research-focused insights shown above.
        profile = [
            f"Study type: {ki.study_type or 'Not identified'}",
            f"Sample / participants: {ki.sample or 'Not reported'}",
            f"Research problem: {ki.problem or 'Not clearly identified'}",
            f"Methods / models: {', '.join(ki.models) or 'Not identified'}",
            f"Datasets: {', '.join(ki.datasets) or 'Not reported'}",
            f"Evaluation metrics: {', '.join(ki.metrics) or 'Not reported'}",
        ]
        sections = [
            {"heading": "At a glance", "body": [
                f"Word count: {a.word_count:,}",
                f"Estimated reading time: {insights.reading_minutes} min",
                f"Sections detected: {len(insights.section_words or {})}",
            ]},
            {"heading": "Study profile", "body": profile},
            {"heading": "Key findings", "body": ki.findings or ["No explicit findings were extracted from this paper."]},
            {"heading": "Future research directions", "body": gaps.future_work or ["The paper does not clearly state future research directions."]},
        ]
        limitations = [f"Reported limitation: {item}" for item in gaps.limitations]
        sections.append({"heading": "Limitations and areas to investigate", "body": limitations or ["No explicit limitations were detected in the paper."]})
        if insights.section_words:
            sections.append({"heading": "Paper structure", "body": [
                f"{name.replace('_', ' ').title()}: {count:,} words"
                for name, count in insights.section_words.items()
            ]})

        download(
            "Download insights (PDF)",
            lambda: build_selected_pdf([{"title": f"Research insights — {ki.title or a.name}", "sections": sections}]),
            f"{safe_filename(a.name)}_insights.pdf", "application/pdf", f"dl_insights_pdf_{a.sha256}", ctx.log,
        )
