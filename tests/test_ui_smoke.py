"""Runs app.py and every tab against a recording stand-in for Streamlit (see tests/ui_stub.py).

Checks: no exceptions, exports build, hostile paper text reaches Streamlit only in escaped form. It cannot check how
the page looks or behaves in a browser.
"""
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import qa
from core.config import LIMITS
from core.security import RateLimiter
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.sample_papers import PAPER_C
from tests.ui_stub import FakeUpload, installed, run_app

EVIL = '<img src=x onerror=alert(1)> **bold** [click](http://evil.example/p) ![i](http://evil.example/t.png) $$x$$'
HOSTILE = (f"{EVIL}\n{EVIL}, Ada Lovelace\nAbstract\n"
           f"In this paper we propose {EVIL} a method for detecting plant disease from leaf images.\n"
           + "We trained a convolutional neural network on the PlantVillage dataset with ResNet-50. " * 12
           + "\n1. Introduction\n" + "Plant disease causes crop loss every year around the world. " * 12
           + "\n2. Results\n" + "Accuracy reached 95.2% on the test set of leaf images. " * 12
           + f"\n3. Conclusion\nWe conclude {EVIL} that the method works. " * 3)


def _unescaped_markup(text: str):
    return (re.search(r"(?<!\\)<[a-zA-Z/!]", text) or re.search(r"(?<!\\)\]\(", text) or re.search(r"(?<!\\)!\[", text)
            or re.search(r"(?<!\\)\$\$", text))


def _downloads(st):
    return {a[0]: k["data"] for a, k in st.called("download_button")}


def test_welcome_screen_without_papers_stops_cleanly():
    with installed() as st:
        assert run_app(ROOT, st) == "stop"
        html = " ".join(str(a) for a, _ in st.called("markdown"))
        assert "Research Insights" in html and "PDF Reports" in html


def test_papers_render_every_tab_and_build_pdf_downloads():
    sha_a = validate_upload("a.txt", SAMPLE.encode()).sha256
    with installed() as st:
        st.uploads = [FakeUpload("a.txt", SAMPLE.encode()), FakeUpload("c.txt", PAPER_C.encode())]
        assert run_app(ROOT, st) is None
        d_all = _downloads(st)
        assert {"All summaries (PDF)", "Full comparison (PDF)", "Comparison table (PDF)"} <= set(d_all)
        assert all(d_all[k][:4] == b"%PDF" for k in ("All summaries (PDF)", "Full comparison (PDF)", "Comparison table (PDF)"))
        tabs = st.called("tabs")[0][0][0]
        assert len(tabs) == 6

    with installed() as st:
        st.uploads = [FakeUpload("a.txt", SAMPLE.encode()), FakeUpload("c.txt", PAPER_C.encode())]
        st.session_state.workspace_paper_sel = sha_a
        assert run_app(ROOT, st) is None
        d_one = _downloads(st)
        assert {"Download summary (PDF)", "Download paper card (PDF)", "Download insights (PDF)"} <= set(d_one)
        assert all(d_one[k][:4] == b"%PDF" for k in ("Download summary (PDF)", "Download paper card (PDF)", "Download insights (PDF)"))
        texts = " ".join(t for _, t in st.texts())
        for needle in ("Contributions stated by the authors", "Quality checklist", "Study profile", "Paper structure"):
            assert needle in texts, needle


def test_custom_length_and_download_pack_build_pdfs():
    with installed() as st:
        st.uploads = [FakeUpload("a.txt", SAMPLE.encode())]
        st.session_state.summary_len = "Custom"
        st.session_state.summary_custom_words = 120
        st.session_state.show_download_pack = True
        st.session_state.pack_content = ["Full summary", "Research insights"]
        st.clicked.add("Create PDF")
        assert run_app(ROOT, st) is None
        d = _downloads(st)
        assert d["Download summary (PDF)"][:4] == b"%PDF"
        assert d["Download PDF"][:4] == b"%PDF"


def test_hostile_paper_text_is_escaped_everywhere_it_is_shown():
    with installed() as st:
        st.uploads = [FakeUpload("evil.txt", HOSTILE.encode())]
        assert run_app(ROOT, st) is None
        shown = st.texts()
        assert any("img src" in t for _, t in shown)                       # the text is displayed (as text)
        bad = [(m, t[:80]) for m, t in shown if _unescaped_markup(t)]
        assert not bad, bad
        assert not [1 for n, a, k in st.calls if k.get("unsafe_allow_html") and "evil" in str(a)]
        d = _downloads(st)
        assert d["Download summary (PDF)"][:4] == b"%PDF" and d["Download paper card (PDF)"][:4] == b"%PDF"


def test_ask_tab_with_a_fake_model_shows_sections_and_answer_check():
    saved_gen, saved_lim = qa.gemini_generate, qa._global_limiter
    old_key = os.environ.get("GEMINI_API_KEY")
    os.environ["GEMINI_API_KEY"] = "test-key-not-real"
    qa.gemini_generate = lambda system, prompt: "ResNet-50 reached 96.4% accuracy [1]."
    qa._global_limiter = RateLimiter(LIMITS.qa_global_calls_per_hour, 3600)
    try:
        with installed() as st:
            st.uploads = [FakeUpload("p.txt", SAMPLE.encode())]
            st.session_state.qa_consent = True
            st.text_inputs["Or ask your own question"] = "What accuracy did ResNet-50 achieve?"
            st.clicked.add("Ask")
            assert run_app(ROOT, st) is None
            hist = list(st.session_state.qa_history.values())[0]
            assert len(hist) == 1 and hist[0].sources and all(s.section for s in hist[0].sources)
            texts = " ".join(t for _, t in st.texts()).replace("\\", "")
            assert "Excerpt 1 \u2022" in texts and "cited this excerpt" in texts
            assert "Answer check:" in texts
    finally:
        qa.gemini_generate, qa._global_limiter = saved_gen, saved_lim
        if old_key is None:
            os.environ.pop("GEMINI_API_KEY", None)
        else:
            os.environ["GEMINI_API_KEY"] = old_key


def test_ask_tab_without_consent_does_not_call_the_model():
    old = os.environ.get("GEMINI_API_KEY")
    os.environ["GEMINI_API_KEY"] = "test-key-not-real"
    saved = qa.gemini_generate
    calls = []
    qa.gemini_generate = lambda s, p: calls.append(1) or "x"
    try:
        with installed() as st:
            st.uploads = [FakeUpload("p.txt", SAMPLE.encode())]
            st.text_inputs["Or ask your own question"] = "What accuracy did ResNet-50 achieve?"
            st.clicked.add("Ask")
            run_app(ROOT, st)
            assert not calls and any("tick the box" in str(a) for a, _ in st.called("warning"))
    finally:
        qa.gemini_generate = saved
        if old is None:
            os.environ.pop("GEMINI_API_KEY", None)
        else:
            os.environ["GEMINI_API_KEY"] = old
