"""Result views. Untrusted text always goes through ui.components / core.security helpers."""
import streamlit as st

from core.compare import Comparison, similarity_band
from core.security import badge_md, escape_markdown
from ui.components import bullets, labeled, plain


def _tick(ok: bool) -> str:
    return "\u2705" if ok else "\u26a0\ufe0f"


def _rows(items: list) -> list:
    """Split items into rows of 2 or 3 so that no row leaves an empty slot beside a card.
    Columns per row are chosen to waste the fewest slots (3 papers: one row of 3; 4: 2+2; 5: 3+2; 7: 2+2+2+1)."""
    n = len(items)
    if n <= 1:
        return [items] if items else []
    width = min((2, 3), key=lambda k: ((-n) % k, -k))
    return [items[i:i + width] for i in range(0, n, width)]


def _join(items) -> str:
    return ", ".join(items) if items else "None"


def render_setup_status(s: dict) -> None:
    """Checklist built from booleans and file names only. Never shows the key."""
    with st.container(border=True):
        st.markdown(_tick(s["env_file"]) + " `.env` file found next to `app.py`")
        st.markdown(_tick(s["key_set"]) + " `GEMINI_API_KEY` is set")
        st.markdown(_tick(s["sdk_installed"]) + " `google-genai` library installed")
        labeled("Model", s["model"])
        if s["env_is_rtf"]:
            st.warning("Your .env was saved as Rich Text, so the key can't be read. Re-create it as plain text.")
        if s["stray_env_files"]:
            st.warning(escape_markdown("Found " + ", ".join(s["stray_env_files"]) +
                                       ". The file must be named exactly .env (no extension)."))


def render_comparison(c: Comparison) -> None:
    n = len(c.labels)
    with st.container(border=True):
        st.markdown("##### Papers compared")
        st.markdown(badge_md([f"{lab} ({name})" if lab != name else name for lab, name in zip(c.labels, c.names)], color="blue"))

    if c.key_differences:
        with st.container(border=True):
            st.markdown("##### Key differences at a glance")
            bullets(c.key_differences)

    sim_col, ov_col = st.columns([2, 3])
    with sim_col, st.container(border=True):
        st.markdown("##### Topic overlap across papers")
        rows = [{"Paper": c.labels[i], **{c.labels[j]: f"{c.similarity[i][j]:.0%}" for j in range(n)}}
                for i in range(n)]
        st.caption("Shared vocabulary, 0–100%", help="Scores run from 0% to 100% and reflect shared vocabulary. Higher scores suggest more overlap in wording and topics, but do not show whether findings agree.")
        st.dataframe(rows, hide_index=True, use_container_width=True)
        i, j, v = c.most_similar
        st.caption(escape_markdown(
            f"Most similar pair: {c.labels[i]} & {c.labels[j]} ({v:.0%}, {similarity_band(v)} overlap)."))

    with ov_col, st.container(border=True):
        st.markdown("##### Side-by-side overview")
        st.dataframe(c.overview, hide_index=True, use_container_width=True)

    with st.container(border=True):
        st.markdown("##### Research problem, findings & limitations per paper")
        for chunk in _rows(list(zip(c.labels, c.details))):
            for col, (lab, d) in zip(st.columns(len(chunk)), chunk):
                with col, st.container(border=True):
                    st.markdown(badge_md([lab], color="blue"))
                    if d["problem"]:
                        st.markdown("**Problem**")
                        plain(d["problem"])
                    if d["findings"]:
                        st.markdown("**Key findings**")
                        bullets(d["findings"])
                    if d["limitations"]:
                        st.markdown("**Stated limitations**")
                        bullets(d["limitations"])
                    if not (d["problem"] or d["findings"] or d["limitations"]):
                        st.caption("Nothing detected.")

    # Layout follows the content: a section with nothing to show is left out, and cards share the full width
    # instead of sitting next to an empty column.
    common = []
    for aspect, ov in c.overlap.items():
        if ov.shared_all:
            common.append((f"{aspect} shared by all", _join(ov.shared_all)))
        for item, owners in ov.partial:
            common.append((f"{aspect} shared by {', '.join(c.labels[k] for k in owners)}", item))
    if c.shared_terms:
        common.append(("Common themes", _join(c.shared_terms)))
    with st.container(border=True):
        st.markdown("##### Commonalities")
        if common:
            for label, value in common:
                labeled(label, value)
        else:
            st.caption("No shared datasets, models, metrics or themes were detected.")

    with st.container(border=True):
        st.markdown("##### Differences")
        per_paper = []
        for k, lab in enumerate(c.labels):
            items = [f"{aspect}: {_join(ov.unique[k])}" for aspect, ov in c.overlap.items() if ov.unique[k]]
            if c.distinct_terms[k]:
                items.append("Distinctive themes: " + _join(c.distinct_terms[k]))
            per_paper.append((lab, items))
        for chunk in _rows(per_paper):
            for col, (lab, items) in zip(st.columns(len(chunk)), chunk):
                with col, st.container(border=True):
                    st.markdown(badge_md([lab], color="blue"))
                    if items:
                        bullets(items)
                    else:
                        st.caption("No distinguishing features detected.")

    has_next = bool(c.opportunities or c.future_work)
    if c.metric_rows:
        with st.container(border=True):
            st.markdown("##### Reported metric values")
            st.dataframe(c.metric_rows, hide_index=True, use_container_width=True)
            if c.metric_notes:
                st.markdown("**Exact gaps**")
                bullets(c.metric_notes)
    if has_next:
        with st.container(border=True):
            st.markdown("##### Possible research opportunities")
            if c.opportunities:
                bullets(c.opportunities)
            elif c.most_similar[2] < 0.3:
                st.caption("Papers cover quite different topics; compare closer papers for targeted prompts.")
            if c.future_work:
                st.markdown("**Future work stated by the authors**")
                bullets([f"{c.labels[i]}: {s}" for i, s in c.future_work])
    if not c.metric_rows and not has_next:
        st.caption("Not shown because none were detected for this selection: numeric metric values, "
                   "research opportunities and stated future work.")
    elif not c.metric_rows:
        st.caption("Numeric metric values are not shown because none were detected for this selection.")
    elif not has_next:
        st.caption("Research opportunities are not shown because none were detected for this selection.")
