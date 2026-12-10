"""Research gaps tab: limitations and future work stated by the authors."""
import streamlit as st

from core.security import escape_markdown
from ui.components import bullets, pick_paper_prompt
from ui.tabs.context import TabContext


def render(ctx: TabContext) -> None:
    if ctx.show_all and len(ctx.analyses) > 1:
        pick_paper_prompt(ctx.analyses, "gaps", "🔎", "Choose a paper to see its research gaps",
                          "Limitations and future-work statements are shown for one paper at a time.")
        return
    g = ctx.a.gaps
    m1, m2 = st.columns(2)
    m1.metric("Stated limitations", len(g.limitations))
    m2.metric("Future directions", len(g.future_work))

    left, right = st.columns(2)
    with left, st.container(border=True):
        st.markdown("##### Stated limitations")
        if g.source == "none":
            st.info("No limitations or future-work statements were found in this paper.")
        else:
            st.caption(escape_markdown("Found in: " + g.source))
            bullets(g.limitations) if g.limitations else st.caption("None found.")
    with right, st.container(border=True):
        st.markdown("##### Future work")
        bullets(g.future_work) if g.future_work else st.caption("None found.")
