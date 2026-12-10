"""Tailored question suggestions and section-scoped questions."""
import sys, pathlib, os, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dataclasses import replace
from core import qa
from core.config import LIMITS
from core.pipeline import analyze_document
from core.security import RateLimiter
from core.suggest import MAX_SUGGESTIONS, suggest_questions
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.ui_stub import FakeUpload, installed, run_app

A = analyze_document(validate_upload("a.txt", SAMPLE.encode()))


def test_suggestions_use_what_was_found_in_the_paper():
    qs = suggest_questions(A)
    assert 3 <= len(qs) <= MAX_SUGGESTIONS and len(set(qs)) == len(qs)
    assert any("PlantVillage" in q for q in qs) and any(q.endswith("?") for q in qs) and qs[0] == "What problem does this paper address?"
    assert "What are the main contributions of this paper?" in qs


def test_questions_already_asked_are_left_out_and_the_list_refills():
    asked = ["what problem does this paper address", "What are the main contributions of this paper?!"]
    qs = suggest_questions(A, asked)
    assert all(q.lower().rstrip("?") not in [a.lower().rstrip("?!") for a in asked] for q in qs)
    assert "What problem does this paper address?" not in qs and len(qs) >= 3


def test_names_from_the_paper_are_reduced_to_plain_characters():
    evil = "<img src=x onerror=alert(1)> **bold** [x](http://evil.example) `code`\n" + "D" * 300
    a = replace(A, key_info=replace(A.key_info, datasets=[evil], models=[evil], metrics=[evil]))
    for q in suggest_questions(a):
        assert not set(q) & set("<>[]*`\n\"'\\"), q
        assert len(q) < 120
    empty = replace(A, key_info=replace(A.key_info, datasets=["<<<>>>"], models=[], metrics=[]))
    assert any("Which dataset and models were used?" == q for q in suggest_questions(empty))


def test_minimal_paper_still_gets_generic_suggestions():
    flat = analyze_document(validate_upload("f.txt", ("A plain paragraph about leaves and light with nothing structured. " * 30).encode()))
    qs = suggest_questions(flat)
    assert qs and "What problem does this paper address?" in qs and len(qs) <= MAX_SUGGESTIONS


# ------------------------------------------------------------------ UI
class qa_env:
    """A fake Gemini key and model for the duration of a test (so the Ask tab is set up), restored afterwards."""
    def __init__(self, prompts=None):
        self.prompts = prompts

    def __enter__(self):
        self.saved = (qa.gemini_generate, qa._global_limiter, os.environ.get("GEMINI_API_KEY"))
        os.environ["GEMINI_API_KEY"] = "test-key-not-real"
        qa.gemini_generate = lambda s, p: (self.prompts.append(p) if self.prompts is not None else None, "It reports 96.4% accuracy [1].")[1]
        qa._global_limiter = RateLimiter(LIMITS.qa_global_calls_per_hour, 3600)

    def __exit__(self, *a):
        qa.gemini_generate, qa._global_limiter, old = self.saved
        os.environ.pop("GEMINI_API_KEY", None) if old is None else os.environ.__setitem__("GEMINI_API_KEY", old)


def _ask(setup, prompts=None, text=SAMPLE):
    with qa_env(prompts):
        with installed() as st:
            st.uploads = [FakeUpload("a.txt", text.encode())]
            st.session_state.qa_consent = True
            setup(st)
            assert run_app(ROOT, st) is None
            return st


def _labels(st):
    return [a[0].replace("\\", "") for a, k in st.called("button") if (k.get("key") or "").startswith("sugg_")]


def test_ui_shows_tailored_suggestions_and_a_click_sends_that_question():
    st = _ask(lambda st: None)
    labels = _labels(st)
    assert any("PlantVillage" in l for l in labels) and len(labels) <= MAX_SUGGESTIONS
    prompts = []
    _ask(lambda st: st.session_state.update(qa_pending="How was the PlantVillage dataset used?"), prompts)
    assert prompts and "How was the PlantVillage dataset used?" in prompts[0]


def test_ui_asked_questions_disappear_from_the_suggestions():
    with qa_env():
        with installed() as st:
            st.uploads = [FakeUpload("a.txt", SAMPLE.encode())]
            st.session_state.qa_consent = True
            st.session_state.qa_pending = "What problem does this paper address?"
            assert run_app(ROOT, st) is None
            st.clicked.clear()
            st.calls.clear()
            with installed(st):
                assert run_app(ROOT, st) is None
            labels = _labels(st)
    assert labels and "What problem does this paper address?" not in labels


def test_ui_section_scope_limits_the_excerpts_to_that_section():
    sha = validate_upload("a.txt", SAMPLE.encode()).sha256

    def ask(section):
        def setup(st):
            if section:
                st.session_state[f"qa_section_{sha}"] = section
            st.text_inputs["Or ask your own question"] = "What accuracy was reached?"
            st.clicked.add("Ask")
        prompts = []
        _ask(setup, prompts)
        return prompts[0]
    whole, scoped = ask(None), ask("methodology")
    assert "PlantVillage" in whole and "PlantVillage" in scoped
    assert "Agriculture feeds billions" not in scoped and "Farmers in rural regions" not in scoped        # other sections are not sent
    st = _ask(lambda st: None)
    sel = [a for a, k in st.called("selectbox") if a[0] == "Limit questions to"]
    assert sel and sel[0][1][0] is None and "methodology" in sel[0][1]
    flat = ("A plain paragraph about leaves and light with nothing structured. " * 30)
    st2 = _ask(lambda st: None, text=flat)
    assert not [1 for a, k in st2.called("selectbox") if a[0] == "Limit questions to"]
