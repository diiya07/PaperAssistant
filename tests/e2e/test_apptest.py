"""Tests with Streamlit's own AppTest: the real app runs in-process with real widgets, but no browser is needed.
Run with RUN_E2E=1 (see tests/e2e/conftest.py). AppTest's support for some widgets (like file upload) depends on the
Streamlit version, so these tests only use the sample-paper button and plain widgets."""
import os
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.skipif(os.environ.get("RUN_E2E") != "1", reason="set RUN_E2E=1 to run the real-Streamlit tests")


def _app():
    testing = pytest.importorskip("streamlit.testing.v1", reason="streamlit is not installed")
    for key in ("GEMINI_API_KEY", "AUTH_MODE", "PERSISTENT_HISTORY", "TRUSTED_PROXY_SECRET", "HISTORY_DB"):
        os.environ.pop(key, None)
    return testing.AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)


def _sidebar_button(at, label):
    return [b for b in at.sidebar.button if b.label == label][0]


def test_welcome_screen_runs_without_an_exception():
    at = _app().run()
    assert not at.exception and len(at.tabs) == 0


def test_samples_run_every_tab_in_real_streamlit():
    at = _app().run()
    _sidebar_button(at, "Load sample papers").click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert len(at.tabs) == 8
    assert {m.label for m in at.metric} >= {"Words", "Reading time"}


def test_custom_summary_length_and_citation_style_are_wired_to_real_widgets():
    at = _app().run()
    _sidebar_button(at, "Load sample papers").click().run()
    at.radio(key="summary_len").set_value("Custom").run()
    at.slider(key="summary_custom_words").set_value(120).run()
    assert not at.exception
    assert any("120" in c.value for c in at.caption)
    at.selectbox(key="cite_style").set_value("IEEE").run()
    assert not at.exception


def test_bad_login_configuration_stops_the_app_with_a_message():
    os.environ["AUTH_MODE"] = "sesame"
    try:
        testing = pytest.importorskip("streamlit.testing.v1")
        at = testing.AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
        assert not at.exception and any("AUTH_MODE must be" in e.value for e in at.error)
    finally:
        os.environ.pop("AUTH_MODE", None)
