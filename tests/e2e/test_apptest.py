"""Tests with Streamlit's own AppTest: the real app runs in-process with real widgets, no browser needed.
Run with RUN_E2E=1 (see tests/e2e/conftest.py).
"""
import os
import pathlib

import pytest

from core.pipeline import analyze_document
from core.validators import validate_upload

ROOT = pathlib.Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.skipif(os.environ.get("RUN_E2E") != "1", reason="set RUN_E2E=1 to run the real-Streamlit tests")


def _app():
    testing = pytest.importorskip("streamlit.testing.v1", reason="streamlit is not installed")
    for key in ("GEMINI_API_KEY", "AUTH_MODE", "PERSISTENT_HISTORY", "TRUSTED_PROXY_SECRET", "HISTORY_DB"):
        os.environ.pop(key, None)
    return testing.AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)


def _sample_analyses():
    s1 = ROOT / "samples" / "sample_paper_1_plant_resnet.txt"
    s2 = ROOT / "samples" / "sample_paper_3_vgg.txt"
    a1 = analyze_document(validate_upload(s1.name, s1.read_bytes()))
    a2 = analyze_document(validate_upload(s2.name, s2.read_bytes()))
    return {a1.sha256: a1, a2.sha256: a2}, a1.sha256


def test_welcome_screen_runs_without_an_exception():
    at = _app().run()
    assert not at.exception and len(at.tabs) == 0


def test_loaded_papers_run_every_tab_in_real_streamlit():
    analyses, first_sha = _sample_analyses()
    at = _app()
    at.session_state["analyses"] = analyses
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert len(at.tabs) == 6
    at.selectbox(key="workspace_paper_sel").set_value(first_sha).run()
    assert not at.exception, [e.value for e in at.exception]
    assert {"Words", "Sections", "Datasets / models"} <= {m.label for m in at.metric}


def test_custom_summary_length_is_wired_to_real_widgets():
    analyses, first_sha = _sample_analyses()
    at = _app()
    at.session_state["analyses"] = {first_sha: analyses[first_sha]}
    at.run()
    at.radio(key="summary_len").set_value("Custom").run()
    at.slider(key="summary_custom_words").set_value(120).run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("words" in m.value.lower() for m in at.markdown)
