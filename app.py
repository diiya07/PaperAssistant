"""Intelligent Research Paper Summarization Assistant - Streamlit entry point (UI only)."""
import streamlit as st

st.set_page_config(page_title="Paper Assistant", page_icon="📄", layout="wide", initial_sidebar_state="collapsed")

from core.config import LIMITS  # noqa: E402
from core.extractors import ExtractionError  # noqa: E402
from core.paper_name import paper_title  # noqa: E402
from core.pipeline import PaperAnalysis, analyze_document  # noqa: E402
from core.sections import SECTION_LABELS  # noqa: E402
from core.security import RateLimiter, badge_md, escape_markdown, get_logger, load_env, safe_label  # noqa: E402
from core.validators import ValidationError, validate_batch  # noqa: E402
from ui import welcome  # noqa: E402
from ui.components import error_lines, hero, static_html  # noqa: E402
from ui.download_pack import open_dialog  # noqa: E402
from ui.notices import duplicate_notice  # noqa: E402
from ui.sidebar import manage_papers_panel, remove_paper  # noqa: E402  (panels now live in the top bar)
from ui.styles import inject_styles  # noqa: E402
from ui.tabs import ask, compare, gaps, insights, sections, summary  # noqa: E402
from ui.tabs.context import build_context  # noqa: E402

load_env()
log = get_logger()
inject_styles()

# ------------------------------------------------------------------ session state (memory only)
st.session_state.setdefault("analyses", {})        # sha256 -> PaperAnalysis
st.session_state.setdefault("uploader_gen", 0)
st.session_state.setdefault("qa_history", {})       # sha256 -> [(question, answer, excerpts)]
st.session_state.setdefault("seen_uploads", set())   # (name, size) already analysed
st.session_state.setdefault("upload_errors", [])
st.session_state.setdefault("qa_limiter", RateLimiter(LIMITS.qa_calls_per_window, LIMITS.qa_window_seconds))
analyses: dict = st.session_state.analyses

_ALL_PAPERS = "__all__"
_UPLOAD_HELP = f"1 to {LIMITS.max_files} files, {LIMITS.max_file_bytes // (1024 * 1024)} MB each."


def paper_uploader(prefix: str):
    """The one upload widget. Only one is ever on screen: in the hero before papers exist, in 'Add papers' after."""
    return st.file_uploader(
        "Upload PDF, DOCX or TXT", type=["pdf", "docx", "txt"], accept_multiple_files=True,
        key=f"{prefix}_{st.session_state.uploader_gen}", label_visibility="collapsed", help=_UPLOAD_HELP,
    )


def add_papers_popover():
    with st.popover("Add papers", use_container_width=True):
        st.caption(f"Add up to {LIMITS.max_files} papers ({LIMITS.max_file_bytes // (1024 * 1024)} MB max each).")
        return paper_uploader("add_uploader")


def clear_session() -> None:
    st.session_state.analyses = {}
    st.session_state.qa_history = {}
    st.session_state.seen_uploads = set()
    for k in ("feedback", "abstractive_summaries",
              "pack_papers", "pack_content", "pack_summary_len", "show_download_pack"):
        st.session_state.pop(k, None)
    st.session_state.upload_errors = []
    st.session_state.uploader_gen += 1


def _workspace_topbar(slot, analyses_count: int, with_uploader: bool = False):
    with slot.container(), st.container(key="topbar"):
        c_brand, c_dl, c_add, c_papers, c_clear = st.columns(
            [4.2, 1.5, 1.35, 1.35, 1.6], vertical_alignment="center", gap="small")
        with c_brand:
            static_html(welcome.brand())
        with c_add:
            up = add_papers_popover() if with_uploader else None
            if not with_uploader:
                add_papers_popover()
    return c_dl, c_papers, c_clear, up


# ------------------------------------------------------------------ top bar + header
had_papers = bool(analyses)
topbar_slot, hero_slot, uploads = st.empty(), st.empty(), None
if had_papers:
    _c_dl, _c_papers, _c_clear, uploads = _workspace_topbar(topbar_slot, len(analyses), with_uploader=True)
    with hero_slot.container():
        hero()
else:
    with topbar_slot.container(), st.container(key="topbar-welcome"):
        _c_brand, _c_badge = st.columns([4, 2], vertical_alignment="center", gap="small")
        with _c_brand:
            static_html(welcome.brand())
        with _c_badge:
            static_html(welcome.topbar_badge())
    with hero_slot.container(), st.container(key="hero-xl"):
        _, _mid, _ = st.columns([1, 3, 1])
        with _mid:
            static_html(welcome.hero_intro())
            uploads = paper_uploader("hero_uploader")
            static_html(welcome.hero_trust())

# ------------------------------------------------------------------ analysis (automatic on upload)
files = None
if uploads is not None:
    current_keys = {(u.name, u.size) for u in uploads}
    st.session_state.seen_uploads &= current_keys
    fresh = [u for u in uploads if (u.name, u.size) not in st.session_state.seen_uploads]
    if fresh:
        picked = fresh[: LIMITS.max_files + 1]
        files = [(u.name, u.getvalue()) for u in picked]
        st.session_state.seen_uploads.update((u.name, u.size) for u in picked)
if files:
    valid, errors = validate_batch(files)
    added = 0
    for vf in valid:
        if vf.sha256 in analyses:
            errors.append(f"{vf.name}: already loaded.")
            continue
        if len(analyses) >= LIMITS.max_files:
            errors.append(f"Session limit reached ({LIMITS.max_files} papers). Remove a paper or clear session to add more.")
            break
        try:
            with st.spinner(f"Analyzing {escape_markdown(vf.name)} ..."):
                analyses[vf.sha256] = analyze_document(vf)
            added += 1
        except (ValidationError, ExtractionError) as exc:
            errors.append(f"{vf.name}: {exc}")
        except Exception as exc:                      # never show stack traces or content
            log.error("analysis failed: %s", type(exc).__name__)
            errors.append(f"{vf.name}: unexpected error while analyzing this file.")
    st.session_state.upload_errors = errors
    if added:
        st.toast(f"Analyzed {added} paper(s)", icon="\u2705")

if analyses and not had_papers:
    _c_dl, _c_papers, _c_clear, _ = _workspace_topbar(topbar_slot, len(analyses), with_uploader=False)
    with hero_slot.container():
        hero()

if analyses:
    with _c_dl:
        if st.button("Download", key="open_download_pack", use_container_width=True):
            st.session_state["show_download_pack"] = True
    with _c_papers, st.popover(f"Papers ({len(analyses)})", use_container_width=True):
        manage_papers_panel(analyses)
    with _c_clear:
        st.button("Clear session data", key="clear_session", on_click=clear_session, use_container_width=True)
    if st.session_state.get("show_download_pack"):
        open_dialog(analyses, log)
if not analyses:
    if st.session_state.upload_errors:
        with topbar_slot.container(), st.container(key="topbar-error"):
            _c_brand, _c_clear = st.columns([4.5, 1.5], vertical_alignment="center", gap="small")
            with _c_brand:
                static_html(welcome.brand())
            with _c_clear:
                st.button("Clear session data", key="clear_session", on_click=clear_session, use_container_width=True)
    error_lines(st.session_state.upload_errors)
    static_html(welcome.how_it_works())
    static_html(welcome.feature_grid())
    static_html(welcome.privacy_note())
    static_html(welcome.footer())
    st.stop()

error_lines(st.session_state.upload_errors)
static_html(welcome.kpi_cards(len(analyses)))

# ------------------------------------------------------------------ active paper workspace bar
show_all = False
if len(analyses) > 1:
    sw1, sw2 = st.columns([5, 1.4], vertical_alignment="bottom")
    with sw1:
        selected = st.selectbox(
            f"View paper ({len(analyses)} of {LIMITS.max_files} papers loaded)",
            [_ALL_PAPERS] + list(analyses), index=0, key="workspace_paper_sel",
            format_func=lambda k: f"All papers ({len(analyses)})" if k == _ALL_PAPERS else safe_label(paper_title(analyses[k])),
        )
    show_all = selected == _ALL_PAPERS
    sha = next(iter(analyses)) if show_all else selected
    if not show_all:
        with sw2:
            if st.button("Remove paper", key=f"rm_top_{sha}", use_container_width=True):
                remove_paper(sha)
                st.rerun()
else:
    sha = next(iter(analyses))

a: PaperAnalysis = analyses[sha]
ki, ins = a.key_info, a.insights
ctx = build_context(analyses, sha, log, show_all=show_all)

if show_all:
    with st.container(border=True):
        st.subheader("All loaded papers")
        st.markdown(badge_md([paper_title(p) for p in analyses.values()], color="blue"))
else:
    with st.container(border=True):
        st.subheader(escape_markdown(paper_title(a)))
        meta_badges = [f"{len(analyses)} / {LIMITS.max_files} papers"]
        meta_badges.extend(x for x in (", ".join(ki.authors), str(ki.year) if ki.year else "", a.name) if x)
        st.markdown(badge_md(meta_badges, color="blue"))
        m1, m3, m4 = st.columns(3)
        m1.metric("Words", f"{a.word_count:,}")
        m3.metric("Sections", len(a.sections_found) if a.has_sections else 0)
        m4.metric("Datasets / models", f"{len(ki.datasets)} / {len(ki.models)}")
        if a.has_sections:
            st.markdown(badge_md([SECTION_LABELS[c] for c in a.sections_found], color="blue"))
    for _note in a.notes:
        st.info(escape_markdown(_note))
    if a.truncated:
        st.warning(f"Very long document: only the first {LIMITS.max_extracted_chars:,} characters were analyzed.")

duplicate_notice(analyses)

TABS = (("\U0001F4DD Summary", summary), ("\U0001F9E9 Sections", sections), ("\U0001F4CA Insights", insights),
        ("\U0001F50D Gaps", gaps), ("\u2696\uFE0F Compare", compare), ("\U0001F4AC Ask", ask))
for tab, (_label, module) in zip(st.tabs([t[0] for t in TABS]), TABS):
    with tab:
        module.render(ctx)
