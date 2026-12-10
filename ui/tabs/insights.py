"""Insights tab: readability, top keywords, references count, and citation builder."""
import streamlit as st

from core.bibliography import BibItem, build_bibliography
from core.citations import STYLES, format_citation, parse_year
from core.export import build_text_pdf
from core.export_docx import build_text_docx
from core.security import badge_md, escape_markdown, safe_filename
from ui.components import pick_paper_prompt
from ui.tabs.common import download
from ui.tabs.context import TabContext, cited_info

_WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _readability_band(ins) -> str:
    if ins.reading_label.startswith("Not available") or ins.reading_label.startswith("Too short"):
        return "n/a"
    if ins.reading_ease >= 60:
        return "Easy"
    if ins.reading_ease >= 40:
        return "Moderate"
    if ins.reading_ease >= 20:
        return "Difficult"
    return "Very difficult"


def render(ctx: TabContext) -> None:
    if ctx.show_all and len(ctx.analyses) > 1:
        pick_paper_prompt(ctx.analyses, "insights", "\U0001F4CA", "Choose a paper to see its insights",
                          "Readability, key terms and the citation builder work on one paper at a time. You are viewing all papers right now.")
        return

    a, ki, ins = ctx.a, ctx.a.key_info, ctx.a.insights
    band = _readability_band(ins)
    readability_val = "n/a" if ins.reading_label.startswith("Not available") else f"{ins.reading_ease:.0f} / 100"

    with st.container(key="insights-page"):
        st.markdown("### Paper insights")
        st.caption("Uploaded file: " + escape_markdown(a.name))
        st.caption("Length · readability · references", help="A quick, structured view of this paper’s length, readability and references.")
        i2, i3, i4 = st.columns(3, gap="medium")
        i2.metric("Words", f"{a.word_count:,}")
        i3.metric("Readability", readability_val, delta=band, delta_color="off")
        i4.metric("References found", a.references.count if a.references else 0)

        left, right = st.columns([1, 1], gap="large")
        with left:
            with st.container(border=True, key="insights-readability"):
                st.markdown("#### Readability")
                st.markdown(escape_markdown(ins.reading_label))
                if not ins.reading_label.startswith("Not available") and a.word_count >= 30:
                    st.progress(max(0.0, min(1.0, ins.reading_ease / 100.0)))
                st.caption(escape_markdown(f"Flesch reading ease · {band}"))
                st.caption("Higher = easier to read", help="Higher scores usually indicate shorter sentences and more familiar wording.")
        with right:
            with st.container(border=True, key="insights-keywords"):
                st.markdown("#### Key terms")
                if ins.keywords:
                    st.markdown(badge_md([f"{k} ({c})" for k, c in ins.keywords], color="blue"))
                else:
                    st.caption("No repeated key terms were found.")

        st.markdown("### Citation")
        st.caption("Edit details, then copy or download", help="Edit the paper details and copy or download a formatted citation.")
        with st.container(border=True, key="insights-citation"):
            st.text_input("Title", value=ki.title or "", max_chars=200, key=f"cite_title_{a.sha256}")
            ca, cy = st.columns([3, 1], vertical_alignment="bottom")
            with ca:
                st.text_input("Authors (separate with semicolons or commas)", value=", ".join(ki.authors), max_chars=600,
                              key=f"cite_authors_{a.sha256}")
            with cy:
                year_text = st.text_input("Year (four digits)", value=str(ki.year) if ki.year else "", max_chars=4,
                                          key=f"cite_year_{a.sha256}")
            if year_text.strip() and parse_year(year_text) is None:
                st.caption("Unrecognised year — showing n.d.")
            st.selectbox("Citation style", STYLES, key="cite_style")
            text = format_citation(ctx.cited_ki, a.name, ctx.citation_style, ctx.cited_extra)
            st.code(text, language="bibtex" if ctx.citation_style == "BibTeX" else None)
            if len(ctx.analyses) > 1:
                dl0, dl1, dl2, dl3 = st.columns([1, 1, 1.35, 1.35], vertical_alignment="center")
            else:
                dl0, dl1, _ = st.columns([1, 1, 2], vertical_alignment="center")
                dl2 = dl3 = None
            with dl0:
                download("Citation (PDF)", lambda: build_text_pdf("Citation", [text]),
                         f"{safe_filename(a.name)}_citation.pdf", "application/pdf", f"dl_cite_pdf_{a.sha256}", ctx.log)
            with dl1:
                download("Citation (Word)", lambda: build_text_docx("Citation", [text]),
                         f"{safe_filename(a.name)}_citation.docx", _WORD, f"dl_cite_{a.sha256}", ctx.log)
            if len(ctx.analyses) > 1 and dl2 is not None and dl3 is not None:
                def bibliography() -> str:
                    items = []
                    for p in ctx.analyses.values():
                        ki, extra = cited_info(p)
                        items.append(BibItem(ki, p.name, extra))
                    return build_bibliography(items, ctx.citation_style)
                with dl2:
                    download(f"Bibliography ({len(ctx.analyses)}) (PDF)",
                             lambda: build_text_pdf("Bibliography", [bibliography()]),
                             "bibliography.pdf", "application/pdf", "dl_bibliography_pdf", ctx.log)
                with dl3:
                    download(f"Bibliography ({len(ctx.analyses)}) (Word)",
                             lambda: build_text_docx("Bibliography", [bibliography()]),
                             "bibliography.docx", _WORD, "dl_bibliography", ctx.log)
