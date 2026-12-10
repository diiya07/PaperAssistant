"""Runs app.py and every tab against a recording stand-in for Streamlit (see tests/ui_stub.py).

Checks: no exceptions, exports build, hostile paper text reaches Streamlit only in escaped form. It cannot check how
the page looks or behaves in a browser.
"""
import sys, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import qa
from core.security import RateLimiter
from core.config import LIMITS
from tests.ui_stub import FakeStreamlit, FakeUpload, installed, run_app
from tests.sample_paper import SAMPLE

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
        assert any("Citations in APA, MLA, IEEE" in str(a) for a, _ in st.called("markdown"))


def test_sample_papers_render_every_tab_and_build_every_download():
    with installed() as st:
        st.session_state.want_samples = True
        assert run_app(ROOT, st) is None
        d = _downloads(st)
        assert {"Report (PDF)", "Report (Word)", "Report (Markdown)", "Download citation", "Comparison (PDF)",
                "Comparison (Word)", "Comparison (CSV)"} <= set(d)
        assert d["Report (PDF)"][:4] == b"%PDF" and d["Report (Word)"][:2] == b"PK" and "Summary (about 250" in d["Report (Markdown)"]
        texts = " ".join(t for _, t in st.texts())
        for needle in ("Contributions stated by the authors", "Quality checklist", "Where the words are", "Cite this paper"):
            assert needle in texts, needle
        tabs = st.called("tabs")[0][0][0]
        assert len(tabs) == 8


def test_custom_length_and_citation_style_reach_the_exports():
    with installed() as st:
        st.session_state.want_samples = True
        st.session_state.summary_len = "Custom"
        st.session_state.summary_custom_words = 120
        st.session_state.cite_style = "IEEE"
        assert run_app(ROOT, st) is None
        d = _downloads(st)
        assert "Summary (about 120 words)" in d["Report (Markdown)"] and "Citation (IEEE" in d["Report (Markdown)"]
        assert d["Download citation"].startswith("A. ") or " et al." in d["Download citation"] or '"' in d["Download citation"]
        ext = [k.get("file_name") for a, k in st.called("download_button") if a[0] == "Download citation"][0]
        assert ext.endswith("_citation.txt")
    with installed() as st:
        st.session_state.want_samples = True
        st.session_state.cite_style = "RIS"
        run_app(ROOT, st)
        assert _downloads(st)["Download citation"].startswith("TY  - GEN")
        assert [k["file_name"] for a, k in st.called("download_button") if a[0] == "Download citation"][0].endswith(".ris")


def test_hostile_paper_text_is_escaped_everywhere_it_is_shown():
    with installed() as st:
        st.uploads = [FakeUpload("evil.txt", HOSTILE.encode())]
        assert run_app(ROOT, st) is None
        shown = st.texts()
        assert any("img src" in t for _, t in shown)                       # the text is displayed (as text)
        bad = [(m, t[:80]) for m, t in shown if _unescaped_markup(t)]
        assert not bad, bad
        assert not [1 for n, a, k in st.calls if k.get("unsafe_allow_html") and "evil" in str(a)]
        assert _downloads(st)["Report (PDF)"][:4] == b"%PDF" and _downloads(st)["Report (Word)"][:2] == b"PK"


def test_ask_tab_with_a_fake_model_shows_sections_and_offers_history_download():
    saved_gen, saved_lim = qa.gemini_generate, qa._global_limiter
    import os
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
            md = _downloads(st)["Download Q&A history (Markdown)"]
            assert "What accuracy did ResNet-50 achieve?" in md and "Excerpt 1" in md
            texts = " ".join(t for _, t in st.texts())
            assert "Excerpt 1 \u2022" in texts.replace("\\", "") and "cited this excerpt" in texts
    finally:
        qa.gemini_generate, qa._global_limiter = saved_gen, saved_lim
        if old_key is None:
            os.environ.pop("GEMINI_API_KEY", None)
        else:
            os.environ["GEMINI_API_KEY"] = old_key


def test_ask_tab_without_consent_does_not_call_the_model():
    import os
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
