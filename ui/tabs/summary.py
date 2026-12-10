"""Summary tab: all-papers summary with PDF download, or single-paper full summary matching workspace PDF."""
import streamlit as st

from core.abstractive import AbstractiveError, AbstractiveUnavailable, abstractive_summary, install_hint, is_available
from core.balanced import balanced_summary
from core.brief import build_brief
from core.config import LIMITS
from core.custom_summary import clamp_words, ensure_summary
from core.export import build_card_pdf, build_selected_pdf
from core.export_docx import build_paper_docx
from core.paper_name import paper_title
from core.polish import tidy, tidy_sentence
from core.preprocess import split_sentences
from core.security import badge_md, escape_markdown, safe_filename
from core.summary_card import build_card, card_to_docx
from ui.components import bullets, plain
from ui.tabs.common import download, thumbs
from ui.tabs.context import TabContext

CUSTOM = "Custom"


def _length_label(x) -> str:
    return CUSTOM if x == CUSTOM else f"{x} words"


def _summary_sections_for_pdf(a, summary_len: int, view: str, fallback_text: str, card) -> list[dict]:
    """Build exact PDF blocks matching everything the user reads in the single-paper Summary workspace."""
    sections = []
    brief = build_brief(a)
    if brief.overview or brief.takeaways:
        body = []
        if brief.overview:
            body.append(brief.overview)
        body.extend(f"{t.label}: {t.text}" for t in brief.takeaways)
        if brief.numbers:
            body.append("By the numbers: " + "; ".join(f"{n} {v}" for n, v in brief.numbers))
        body.extend(f"Keep in mind: {c}" for c in brief.caveats)
        sections.append({"heading": "Executive brief", "body": body})

    if fallback_text:
        if view == "By section":
            try:
                parts = balanced_summary(a, summary_len)
            except Exception:
                parts = []
            if parts:
                body = [f"{p.heading}: {' '.join(tidy_sentence(x) for x in p.sentences)}" for p in parts]
            else:
                body = tidy(fallback_text)
        elif view == "Bullets":
            body = [tidy_sentence(x) for x in split_sentences(fallback_text)]
        else:
            body = tidy(fallback_text)
        sections.append({"heading": f"Full summary ({summary_len} words - {view})", "body": body})

    local_ai = st.session_state.get("abstractive_summaries", {}).get(a.sha256)
    if local_ai:
        sections.append({"heading": "Local AI summary", "body": local_ai})

    rows = [f"{r.label}: {r.text}" for r in card.rows if r.label != "Contributions"]
    if rows:
        sections.append({"heading": "At a glance", "body": rows})

    if a.contributions:
        sections.append({"heading": "Contributions stated by the authors", "body": [c.text for c in a.contributions]})

    if not sections:
        sections.append({"heading": "Summary", "body": "No summary text available for this paper."})
    return sections


def _collection_entries_for_pdf(analyses: dict) -> list[dict]:
    """Build exact PDF entries matching the 'All papers at a glance' view."""
    entries = []
    for paper in analyses.values():
        brief = build_brief(paper)
        title = paper_title(paper)
        secs = []
        if brief.overview:
            secs.append({"heading": "Overview", "body": brief.overview})
        if brief.takeaways:
            secs.append({"heading": "Main findings and contributions",
                         "body": [f"{item.label}: {item.text}" for item in brief.takeaways]})
        if brief.caveats:
            secs.append({"heading": "Limitations and future work", "body": list(brief.caveats)})
        if not secs:
            secs.append({"heading": "Summary", "body": "Not enough readable text was found for a concise summary."})
        entries.append({"title": title, "sections": secs})
    return entries


def render(ctx: TabContext) -> None:
    if ctx.show_all and len(ctx.analyses) > 1:
        _render_collection_summary(ctx)
        return

    a = ctx.a
    # ------------------------------------------------------------------ executive brief (above summary workspace)
    _render_brief(a)

    name, style = safe_filename(a.name), ctx.citation_style

    # ------------------------------------------------------------------ summary workspace
    with st.container(border=True, key="summary-controls"):
        choice = st.radio(
            "Summary length",
            list(LIMITS.summary_lengths) + [CUSTOM],
            index=1,
            horizontal=True,
            key="summary_len",
            format_func=_length_label,
        )
        if choice == CUSTOM:
            words = st.slider("Custom length (words)", LIMITS.summary_min_words,
                              LIMITS.summary_max_words, value=300, step=10, key="summary_custom_words")
            try:
                with st.spinner("Building your summary ..."):
                    summary_len = clamp_words(words)
                    text = ensure_summary(a, summary_len)
            except Exception as exc:
                ctx.log.error("custom summary failed: %s", type(exc).__name__)
                st.error("The summary could not be built. Try another length.")
                return
        else:
            summary_len = int(choice)
            text = a.summaries.get(summary_len, "")

    with st.container(border=True, key="summary-content"):
        h_l, h_r = st.columns([1, 2], vertical_alignment="center")
        with h_l:
            st.markdown("##### Full summary")
        with h_r:
            view = st.radio("Format", ["Paragraph", "Bullets", "By section"], horizontal=True,
                            key="summary_view", label_visibility="collapsed")
        if text:
            st.markdown(badge_md([f"{len(text.split())} words"], color="blue"))
            if view == "By section":
                _render_by_section(a, summary_len, text)
            elif view == "Bullets":
                bullets([tidy_sentence(x) for x in split_sentences(text)])
            else:
                plain(tidy(text))
            thumbs("summary", a.sha256, a.name, f"summary:{summary_len}", f"sum_{a.sha256}_{summary_len}")
        else:
            st.info("Not enough readable sentences to build a summary.")

    card = build_card(a)
    export_pdf, export_word = st.columns(2, vertical_alignment="center")
    paper_title_text = paper_title(a)
    with export_pdf:
        download("Summary (PDF)",
                 lambda: build_selected_pdf([{"title": paper_title_text,
                                              "sections": _summary_sections_for_pdf(a, summary_len, view, text, card)}]),
                 f"{name}_summary.pdf", "application/pdf", f"dl_pdf_{a.sha256}", ctx.log)
    with export_word:
        download("Report (Word)", lambda: build_paper_docx(a, summary_len, ctx.cited_ki, style, ctx.cited_extra),
                 f"{name}_report.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                 f"dl_docx_{a.sha256}", ctx.log)

    # ------------------------------------------------------------------ optional local model summary
    _render_local_summary(a, summary_len)

    # ------------------------------------------------------------------ at a glance 3-column grid
    with st.container(border=True):
        st.markdown("##### At a glance")
        st.caption("Uploaded file: " + escape_markdown(a.name))
        rows = [r for r in card.rows if r.label != "Contributions"]
        for i in range(0, len(rows), 3):
            cols = st.columns(3)
            for col, r in zip(cols, rows[i:i + 3]):
                with col, st.container(border=True):
                    st.markdown("**" + escape_markdown(r.label) + "**")
                    plain(r.text) if r.found else st.caption(escape_markdown(r.text))
        c_dl0, c_dl1, _ = st.columns([1, 1, 2], vertical_alignment="center")
        with c_dl0:
            download("Card (PDF)", lambda: build_card_pdf(a, card), f"{name}_card.pdf", "application/pdf",
                     f"dl_card_pdf_{a.sha256}", ctx.log)
        with c_dl1:
            download("Card (Word)", lambda: card_to_docx(a, card), f"{name}_card.docx",
                     "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                     f"dl_card_docx_{a.sha256}", ctx.log)

    # ------------------------------------------------------------------ contributions
    if a.contributions:
        with st.container(border=True):
            st.markdown("##### Contributions stated by the authors")
            for idx, c in enumerate(a.contributions, 1):
                st.markdown(badge_md([f"#{idx}", c.section], color="blue"))
                plain(c.text)


def _render_by_section(a, words: int, fallback: str) -> None:
    """The summary grouped under the paper's own sections (background, method, results, conclusion)."""
    try:
        parts = balanced_summary(a, words)
    except Exception:                                   # a ranking problem must never break the tab
        parts = []
    if not parts:
        plain(tidy(fallback))
        return
    for part in parts:
        st.markdown("**" + escape_markdown(part.heading) + "**")
        plain(" ".join(tidy_sentence(x) for x in part.sentences))


def _render_brief(a) -> None:
    """Short structured read of the paper: overview, key takeaways, numbers and caveats (all copied from the paper)."""
    brief = build_brief(a)
    if not (brief.overview or brief.takeaways):
        return
    with st.container(border=True, key=f"brief_{a.sha256[:12]}"):
        st.markdown("##### Executive brief")
        if brief.overview:
            plain(brief.overview)
        if brief.takeaways:
            st.markdown("**Key takeaways**")
            for t in brief.takeaways:
                st.markdown(badge_md([t.label], color="blue") + " " + escape_markdown(t.text))
        if brief.numbers:
            st.markdown("**By the numbers**")
            st.markdown(badge_md([f"{n} {v}" for n, v in brief.numbers], color="blue"))
        if brief.caveats:
            st.markdown("**Keep in mind**")
            bullets(brief.caveats)
        st.caption("Copied from the paper", help="Every line is copied from the paper's own text or detected values. Check it against the paper.")


def _render_collection_summary(ctx: TabContext) -> None:
    """A concise local synthesis for every loaded paper, with a matching PDF download."""
    with st.container(border=True):
        h_l, h_r = st.columns([3, 1.4], vertical_alignment="center")
        with h_l:
            st.markdown("##### Summary of all loaded papers")
            st.caption(f"Concise synthesis across {len(ctx.analyses)} papers. Select a particular paper above for its full summary.")
        with h_r:
            download("All summaries (PDF)",
                     lambda: build_selected_pdf(_collection_entries_for_pdf(ctx.analyses)),
                     "all_papers_summary.pdf", "application/pdf", "dl_all_summaries_pdf", ctx.log)
        for paper in ctx.analyses.values():
            brief = build_brief(paper)
            with st.container(border=True):
                st.markdown("**Uploaded file:** " + escape_markdown(paper.name))
                if brief.overview:
                    plain(brief.overview)
                if brief.takeaways:
                    st.markdown("**Main findings and contributions**")
                    for item in brief.takeaways:
                        st.markdown(f"**{escape_markdown(item.label)}:** {escape_markdown(item.text)}")
                if brief.caveats:
                    st.markdown("**Limitations and future work**")
                    bullets(brief.caveats)
                if not (brief.overview or brief.takeaways or brief.caveats):
                    st.caption("Not enough readable text was found for a concise summary.")


def _render_local_summary(a, summary_len: int) -> None:
    """Optional abstractive summary using the existing local Transformers integration."""
    with st.container(border=True):
        st.markdown("##### Local AI summary")
        st.caption("Local model · may paraphrase", help="Uses a local Transformers model; generated text may paraphrase or add errors.")
        if not is_available():
            st.caption(escape_markdown(install_hint()))
            return
        cache = st.session_state.setdefault("abstractive_summaries", {})
        cached = cache.get(a.sha256)
        if cached:
            plain(cached)
        if st.button("Generate local summary" if not cached else "Regenerate local summary",
                     key=f"local_summary_{a.sha256}", use_container_width=True):
            try:
                with st.spinner("Writing a local model summary ..."):
                    result = abstractive_summary(a.body_text or a.text, summary_len)
                cache[a.sha256] = result.text
                st.rerun()
            except AbstractiveUnavailable as exc:
                st.info(escape_markdown(str(exc)))
            except AbstractiveError as exc:
                st.warning(escape_markdown(str(exc)))
