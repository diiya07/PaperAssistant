"""Follow-up chat through the Ask tab: memory on/off, last-N window, new conversation, consent."""
import sys, pathlib, os
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import qa
from core.config import LIMITS
from core.qa_export import QAEntry
from core.qa_sources import Source
from core.security import RateLimiter
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.ui_stub import FakeUpload, installed, run_app

SHA = validate_upload("p.txt", SAMPLE.encode()).sha256


def _entry(i):
    return QAEntry(f"Earlier question {i}?", f"Earlier answer {i}.", [Source(1, "Results", "x", False, False)])


def _run(setup, prompts):
    saved_gen, saved_lim, old = qa.gemini_generate, qa._global_limiter, os.environ.get("GEMINI_API_KEY")
    os.environ["GEMINI_API_KEY"] = "test-key-not-real"
    qa.gemini_generate = lambda system, prompt: (prompts.append((system, prompt)), "It was ResNet-50 [1].")[1]
    qa._global_limiter = RateLimiter(LIMITS.qa_global_calls_per_hour, 3600)
    try:
        with installed() as st:
            st.uploads = [FakeUpload("p.txt", SAMPLE.encode())]
            st.text_inputs["Or ask your own question"] = "and which model was used?"
            st.clicked.add("Ask")
            setup(st)
            assert run_app(ROOT, st) is None
            return st
    finally:
        qa.gemini_generate, qa._global_limiter = saved_gen, saved_lim
        os.environ.pop("GEMINI_API_KEY", None) if old is None else os.environ.__setitem__("GEMINI_API_KEY", old)


def test_follow_up_sends_only_the_last_n_turns_in_a_separate_block():
    prompts = []
    hist = [_entry(i) for i in range(6, 0, -1)]                  # newest first, as the app stores it
    st = _run(lambda st: (st.session_state.update(qa_consent=True), st.session_state.setdefault("qa_history", {}).update({SHA: hist})), prompts)
    system, prompt = prompts[0]
    assert "<chat_history>" in prompt and "8. <chat_history>" in system
    assert LIMITS.chat_turns == 4
    for kept in (3, 4, 5, 6):
        assert f"Earlier question {kept}?" in prompt
    for dropped in (1, 2):
        assert f"Earlier question {dropped}?" not in prompt
    assert prompt.index("Earlier question 3?") < prompt.index("Earlier question 6?")          # oldest first
    assert prompt.index("</paper_excerpts>") < prompt.index("<chat_history>") < prompt.index("<question>")
    new = st.session_state.qa_history[SHA]
    assert new[0].question == "and which model was used?" and len(new) == 7


def test_turning_follow_up_chat_off_sends_no_history():
    prompts = []
    _run(lambda st: (st.session_state.update(qa_consent=True, qa_chat=False),
                     st.session_state.setdefault("qa_history", {}).update({SHA: [_entry(1)]})), prompts)
    system, prompt = prompts[0]
    assert "<chat_history>" not in prompt and "<chat_history>" not in system


def test_no_consent_means_nothing_is_sent_even_with_history():
    prompts = []
    st = _run(lambda st: st.session_state.setdefault("qa_history", {}).update({SHA: [_entry(1)]}), prompts)
    assert prompts == [] and any("tick the box" in a[0] for a, _ in st.called("warning"))


def test_history_is_trimmed_to_the_session_limit_and_the_new_conversation_button_exists():
    prompts = []
    hist = [_entry(i) for i in range(LIMITS.qa_history, 0, -1)]
    st = _run(lambda st: (st.session_state.update(qa_consent=True), st.session_state.setdefault("qa_history", {}).update({SHA: hist})), prompts)
    assert len(st.session_state.qa_history[SHA]) == LIMITS.qa_history
    assert any(a[0] == "Start a new conversation" for a, _ in st.called("button"))
