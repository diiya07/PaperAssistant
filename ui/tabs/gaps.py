"""Research gaps tab: summary metrics + 2-column split of author signals vs diagnostic gap checks."""
import streamlit as st

from core.security import badge_md, escape_markdown
from ui.components import bullets, pick_paper_prompt, plain
from ui.tabs.context import TabContext


def render(ctx: TabContext) -> None:
    if ctx.show_all and len(ctx.analyses) > 1:
        pick_paper_prompt(ctx.analyses, "gaps", "\U0001F50D", "Choose a paper to see its research gaps",
                          "Stated limitations, future work and gap checks are shown for one paper at a time. You are viewing all papers right now.")
        return
    a, g = ctx.a, ctx.a.gaps

    m1, m2, m3 = st.columns(3)
    m1.metric("Stated limitations", len(g.limitations))
    m2.metric("Future directions", len(g.future_work))
    m3.metric("Diagnostic hints", len(a.gap_hints))

    author_col, diag_col = st.columns([1, 1])
    with author_col:
        with st.container(border=True):
            st.markdown("##### Stated limitations")
            if g.source == "none":
                st.info("No limitations or future-work statements were found in this paper.")
            else:
                st.caption(escape_markdown("Found in: " + g.source))
                bullets(g.limitations) if g.limitations else st.caption("None found.")
        with st.container(border=True):
            st.markdown("##### Future work")
            bullets(g.future_work) if g.future_work else st.caption("None found.")

    with diag_col, st.container(border=True):
        st.markdown("##### Possible gaps to check")
        if not a.gap_hints:
            st.caption("No diagnostic hints for this paper.")
            return
        for h in a.gap_hints:
            with st.container(border=True):
                st.markdown(badge_md(["Check"], color="orange"))
                plain(h.text)
                st.caption(escape_markdown("Checked: " + h.evidence))
