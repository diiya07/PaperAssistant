"""Ask tab: modern AI Q&A workspace with 1-click research prompts, privacy consent, sources, and answer checks."""
import streamlit as st

from core.answer_check import SKIPPED, SUPPORTED, WEAK, check_answer
from core.chat import ChatTurn, answer_followup, recent_turns
from core.config import LIMITS
from core.multi_qa import PaperText, answer_multi, legend
from core.qa import QAError, is_configured
from core.qa import status as qa_status
from core.qa_export import QAEntry
from core.reading import sections_available
from core.security import badge_md, escape_markdown
from core.suggest import suggest_questions
from ui.components import info_card, plain, plain_paragraphs
from ui.tabs.common import thumbs
from ui.tabs.context import TabContext
from ui.views import render_setup_status

SUGGESTED_QUESTIONS = (
    "What problem does this paper address?",
    "Which dataset and models were used?",
    "What are the main results?",
    "What limitations do the authors mention?",
    "What future work is suggested?",
)

_QUICK_SINGLE = (
    ("Explain Simply", "Explain the core idea, method, and key takeaway of this paper in simple, jargon-free language."),
    ("Critique Methodology", "Critique the methodology, experimental setup, and potential weaknesses or missing controls."),
    ("Extract Specs", "Extract the datasets, models/baselines, evaluation metrics, sample sizes, and headline numbers."),
    ("Draft Related Work", "Write a concise 3-sentence academic related-work summary of what this paper proposes and finds."),
)

_QUICK_MULTI = (
    ("Synthesize Findings", "Synthesize the main agreements, differences, and key takeaways across all loaded papers."),
    ("Compare Methods", "Compare the datasets, models, and evaluation metrics used across all loaded papers."),
    ("Find Gaps & Conflicts", "What limitations, open gaps, or contrasting results appear across these papers?"),
    ("Draft Review Paragraph", "Draft a concise literature-review paragraph explaining how these papers relate to each other."),
)


def _ask_suggested(question: str) -> None:
    st.session_state.qa_pending = question


_ICONS = {SUPPORTED: "\u2705", WEAK: "\u26a0\ufe0f", SKIPPED: "\u2796"}


def _render_check(entry: QAEntry) -> None:
    """Local check of the answer against the excerpts the model was shown (no AI, nothing sent)."""
    check = check_answer(entry.answer, [s.text for s in entry.sources])
    if not check.total:
        return
    st.markdown(badge_md(["Answer check: " + check.summary], color="blue"))
    with st.expander("Verify statements against excerpts"):
        for sc in check.sentences:
            st.markdown(escape_markdown(_ICONS.get(sc.level, "\u2753") + " " + sc.text))
            if sc.level == SKIPPED:
                continue
            notes = [f"{round(sc.overlap * 100)}% of its words are in Excerpt {sc.best_excerpt}" if sc.best_excerpt
                     else "none of its words are in the excerpts"]
            if sc.missing_numbers:
                notes.append("numbers not in any excerpt: " + ", ".join(sc.missing_numbers))
            if sc.missing_quotes:
                notes.append("quoted text not in any excerpt")
            st.caption(escape_markdown("; ".join(notes)))


def _render_entry(entry: QAEntry, sha: str, name: str, number: int) -> None:
    with st.chat_message("user"):
        plain(entry.question)
    with st.chat_message("assistant"):
        plain_paragraphs(entry.answer)
        if entry.legend:
            st.caption(escape_markdown("Papers: " + entry.legend))
        with st.expander(f"Where this answer comes from ({len(entry.sources)} excerpts)"):
            for s in entry.sources:
                with st.container(border=True):
                    tags = [f"Excerpt {s.number} \u2022 {s.section}"]
                    if s.cited:
                        tags.append("Model cited")
                    if s.closest:
                        tags.append("Closest match")
                    st.markdown(badge_md(tags, color="blue" if s.cited else "gray"))
                    if s.cited:
                        st.caption("\u2705 The model cited this excerpt in its answer.")
                    if s.closest:
                        st.caption("\U0001F50E Closest wording match to the answer.")
                    plain(s.text)
        _render_check(entry)
        thumbs("answer", sha, name, f"answer:{number}", f"ans_{sha}_{number}")


def render(ctx: TabContext) -> None:
    a = ctx.a
    if not is_configured():
        c_l, c_r = st.columns([1, 1])
        with c_l:
            info_card("Q&A is not set up",
                      "Add your Gemini key to the .env file and restart the app. "
                      "Everything else in the app works without it.")
        with c_r:
            st.markdown("**Setup checklist**")
            render_setup_status(qa_status())
        return

    with st.container(border=True):
        st.markdown("##### Gemini Q&A workspace")
        agree = st.checkbox("I understand that excerpts of this paper will be sent to Gemini.", key="qa_consent")

        multi = False
        c_scope, c_chat, c_sec = st.columns(3, vertical_alignment="center")
        with c_scope:
            if len(ctx.analyses) >= 2:
                multi = st.radio("Ask about", ["This paper", "All loaded papers"],
                                 index=1 if ctx.show_all else 0, horizontal=True, key="qa_scope") == "All loaded papers"
            else:
                st.caption("Scope: active paper")
        key = "__all_papers__" if multi else a.sha256
        with c_chat:
            use_chat = (not multi) and st.checkbox("Follow-up chat: use my earlier questions as context", value=True, key="qa_chat")
        scope_canon = None
        with c_sec:
            if not multi:
                avail = sections_available(a)
                if len(avail) > 1:
                    names = dict(avail)
                    scope_canon = st.selectbox("Limit questions to", [None] + [c for c, _ in avail], key=f"qa_section_{a.sha256}",
                                               format_func=lambda c: "Whole paper" if c is None else names[c])

    asked = [e.question for e in st.session_state.qa_history.get(key, [])]
    suggestions = SUGGESTED_QUESTIONS if multi else suggest_questions(a, asked)
    quick_actions = _QUICK_MULTI if multi else _QUICK_SINGLE

    with st.container(border=True):
        st.markdown("##### 1-click research prompts")
        for row in (quick_actions[:2], quick_actions[2:]):
            q_cols = st.columns(2)
            for idx, (label, prompt) in enumerate(row):
                with q_cols[idx]:
                    st.button(label, key=f"quick_{key}_{label}", on_click=_ask_suggested,
                              args=(prompt,), use_container_width=True)

        st.markdown("##### Suggested questions")
        sg = st.columns(2)
        for n, q_text in enumerate(suggestions):
            with sg[n % 2]:
                st.button(escape_markdown(q_text), key=f"sugg_{n}", on_click=_ask_suggested,
                          args=(q_text,), use_container_width=True)
        with st.form(f"qa_form_{key}", clear_on_submit=True):
            f_in, f_btn = st.columns([4, 1], vertical_alignment="bottom")
            with f_in:
                typed = st.text_input("Or ask your own question", max_chars=LIMITS.qa_max_question_chars)
            with f_btn:
                submitted = st.form_submit_button("Ask", type="primary", use_container_width=True)

    pending = st.session_state.pop("qa_pending", None)
    question = pending if pending else (typed if submitted else None)
    if question is not None:
        if not agree:
            st.warning("Please tick the box above to continue.")
        else:
            try:
                hist = st.session_state.qa_history.setdefault(key, [])
                turns = recent_turns([ChatTurn(e.question, e.answer) for e in reversed(hist)]) if use_chat else []
                with st.spinner("Asking Gemini ..."):
                    if multi:
                        papers = [PaperText(p.name, p.body_text or p.text, p.section_text) for p in ctx.analyses.values()]
                        res = answer_multi(question, papers, st.session_state.qa_limiter)
                        entry = QAEntry(question, res.answer, res.sources, legend(papers))
                    else:
                        scoped = [(c, b) for c, b in a.section_text if c == scope_canon] if scope_canon else a.section_text
                        body = "\n".join(b for _, b in scoped) if scope_canon else (a.body_text or a.text)
                        res = answer_followup(question, body, turns, st.session_state.qa_limiter, section_text=scoped)
                        entry = QAEntry(question, res.answer, res.sources)
                hist.insert(0, entry)
                del hist[LIMITS.qa_history:]
            except QAError as exc:
                st.warning(escape_markdown(str(exc)))
            except Exception as exc:
                ctx.log.error("qa failed: %s", type(exc).__name__)
                st.error("Something went wrong while answering. Please try again.")

    history = st.session_state.qa_history.get(key, [])
    if history:
        h_c1, _, _ = st.columns(3, vertical_alignment="center")
        with h_c1:
            if st.button("Start a new conversation", key=f"qa_clear_{key}", use_container_width=True):
                st.session_state.qa_history[key] = []
                st.rerun()
    for i, entry in enumerate(history):
        _render_entry(entry, key.replace("__all_papers__", "0" * 64), "All loaded papers" if multi else a.name,
                      len(history) - i)
