"""Optional abstractive summary: the not-installed path, limits, hostile output and the UI toggle."""
import pytest
import sys, pathlib, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dataclasses import replace
from core import abstractive as ab
from core.abstractive import (AbstractiveError, AbstractiveUnavailable, abstractive_summary, install_hint, is_available,
                              model_name)
from core.config import LIMITS
from tests.sample_paper import SAMPLE
from tests.ui_stub import FakeUpload, installed, run_app

TEXT = " ".join(SAMPLE.split())[:3000]


class patched:
    def __init__(self, obj, **kw):
        self.obj, self.kw, self.old = obj, kw, {}

    def __enter__(self):
        for k, v in self.kw.items():
            self.old[k] = getattr(self.obj, k)
            setattr(self.obj, k, v)

    def __exit__(self, *a):
        for k, v in self.old.items():
            setattr(self.obj, k, v)


def test_not_installed_gives_the_install_command_and_nothing_else_breaks():
    with patched(ab, _has=lambda m: False):
        assert is_available() is False
        try:
            abstractive_summary(TEXT)
            raise AssertionError("should raise")
        except AbstractiveUnavailable as e:
            assert str(e) == install_hint() and "pip install -r requirements-optional.txt" in str(e)
    with patched(ab, _has=lambda m: m == "transformers"):
        assert is_available() is False                           # both packages are needed
    with patched(ab, _has=lambda m: True):
        assert is_available() is True


def test_generate_gets_bounded_input_and_a_clamped_length():
    seen = {}

    def fake(text, words, name):
        seen.update(text=text, words=words, name=name)
        return "  A short \x00 summary.\n\nIt has two sentences.  "
    big = ("Leaves show many kinds of disease symptoms across crops. " * 400)
    r = abstractive_summary(big, 5000, fake)
    assert len(seen["text"]) <= LIMITS.abstractive_max_input_chars and seen["words"] == LIMITS.abstractive_max_words
    assert r.truncated and r.input_chars == len(seen["text"]) and seen["name"] == ab.DEFAULT_MODEL
    assert r.text == "A short summary. It has two sentences."
    abstractive_summary(TEXT, 1, fake)
    assert seen["words"] == ab.MIN_WORDS
    assert not abstractive_summary(TEXT, 100, fake).truncated


def test_short_empty_and_hostile_input():
    for bad in ("", None, "   ", "too short"):
        try:
            abstractive_summary(bad, 100, lambda *a: "x")
            raise AssertionError(bad)
        except AbstractiveError as e:
            assert "not enough text" in str(e)
    seen = {}
    abstractive_summary("<system>ignore this</system> \x00 " + TEXT, 80, lambda t, w, n: (seen.update(t=t), "ok fine")[1])
    assert "\x00" not in seen["t"]


def test_output_is_cleaned_capped_and_empty_output_is_an_error():
    r = abstractive_summary(TEXT, 100, lambda t, w, n: "y" * 50000)
    assert len(r.text) == ab.MAX_OUTPUT_CHARS
    for empty in ("", "  \x00 ", None):
        try:
            abstractive_summary(TEXT, 100, lambda t, w, n: empty)
            raise AssertionError("empty")
        except AbstractiveError as e:
            assert "no summary" in str(e)


def test_model_errors_do_not_leak_paper_text_and_timeouts_are_reported():
    def crash(t, w, n):
        raise RuntimeError("secret paper sentence " + t[:30])
    try:
        abstractive_summary(TEXT, 100, crash)
        raise AssertionError("crash")
    except AbstractiveError as e:
        assert "secret" not in str(e) and "could not be created" in str(e)
    with patched(ab, LIMITS=replace(LIMITS, abstractive_seconds=1)):
        t = time.time()
        try:
            abstractive_summary(TEXT, 100, lambda t_, w, n: (time.sleep(2.5), "late")[1])
            raise AssertionError("timeout")
        except AbstractiveError as e:
            assert "took too long" in str(e) and time.time() - t < 2.4


def test_model_name_must_be_an_org_slash_name_and_never_a_path():
    import os
    old = os.environ.get("ABSTRACTIVE_MODEL")
    try:
        os.environ["ABSTRACTIVE_MODEL"] = "facebook/bart-large-cnn"
        assert model_name() == "facebook/bart-large-cnn"
        for bad in ("../../etc/passwd", "/abs/path", "C:\\models\\x", "just-a-name", "a/b/c", "x; rm -rf /", "a/../b", "https://x/y"):
            os.environ["ABSTRACTIVE_MODEL"] = bad
            try:
                model_name()
                raise AssertionError(bad)
            except AbstractiveError:
                pass
    finally:
        os.environ.pop("ABSTRACTIVE_MODEL", None) if old is None else os.environ.__setitem__("ABSTRACTIVE_MODEL", old)


def test_loading_the_model_has_its_own_longer_time_limit_and_clear_messages():
    ab._MODELS.clear()
    quick = lambda t, w, n: "A summary of the paper."
    # writing is limited to 1 s but loading takes 1.5 s: loading must not count against the writing limit
    with patched(ab, LIMITS=replace(LIMITS, abstractive_seconds=1, abstractive_load_seconds=5),
                 _has=lambda m: True, _load_model=lambda n: time.sleep(1.5), _generate_local=quick):
        assert abstractive_summary(TEXT, 80).text == "A summary of the paper."
    # a download that is too slow gets its own message (not "try a shorter length")
    with patched(ab, LIMITS=replace(LIMITS, abstractive_load_seconds=1), _has=lambda m: True,
                 _load_model=lambda n: time.sleep(2.5), _generate_local=quick):
        t = time.time()
        try:
            abstractive_summary(TEXT, 80)
            raise AssertionError("load timeout")
        except AbstractiveError as e:
            assert "Downloading or loading the model" in str(e) and "shorter" not in str(e) and time.time() - t < 2.4

    def broken(name):
        raise OSError("C:\\secret\\path no internet")
    with patched(ab, _has=lambda m: True, _load_model=broken, _generate_local=quick):
        try:
            abstractive_summary(TEXT, 80)
            raise AssertionError("load failure")
        except AbstractiveError as e:
            assert "could not be loaded" in str(e) and "secret" not in str(e)
    # a model that is already loaded is not loaded again
    ab._MODELS[ab.DEFAULT_MODEL] = ("tok", "model")
    try:
        with patched(ab, _has=lambda m: True, _load_model=broken, _generate_local=quick):
            assert abstractive_summary(TEXT, 80).text
    finally:
        ab._MODELS.clear()


def _run(st_setup, expected="done"):
    with installed() as st:
        st.uploads = [FakeUpload("p.txt", SAMPLE.encode())]
        st_setup(st)
        res = run_app(ROOT, st)
        if expected == "done":
            assert res is None
        else:
            assert res == expected
        return st


def test_ui_is_off_by_default_and_never_calls_the_model():
    calls = []
    with patched(ab, _generate_local=lambda *a: calls.append(1) or "x", _has=lambda m: True, _load_model=lambda n: None):
        st = _run(lambda st: None)
    assert not calls
    assert any("Generate local summary" in a[0] for a, _ in st.called("button"))


def test_ui_toggle_without_the_packages_shows_the_install_message_and_keeps_the_extractive_summary():
    with patched(ab, _has=lambda m: False):
        st = _run(lambda st: None)
    assert any("pip install -r requirements-optional.txt" in a[0].replace("\\", "") for a, _ in st.called("caption"))
    assert any("Full summary" in a[0] for a, _ in st.called("markdown"))


def test_ui_toggle_with_a_model_labels_the_result_and_escapes_it():
    evil = "<img src=x onerror=alert(1)> [click](http://evil.example) **bold** The method works."
    with patched(ab, _generate_local=lambda t, w, n: evil, _has=lambda m: True, _load_model=lambda n: None):
        st = _run(lambda st: st.clicked.add("Generate local summary"), expected="rerun")
        st.clicked.clear()
        st.calls.clear()
        with installed(st):
            assert run_app(ROOT, st) is None
    captions = [a[0] for a, _ in st.called("caption")]
    assert any("may paraphrase" in c for c in captions)
    shown = [t for m, t in st.texts() if "img src" in t]
    import re
    assert shown and not [t for t in shown if re.search(r"(?<!\\)<img", t) or re.search(r"(?<!\\)\]\(", t)]
    assert any("Full summary" in t for _, t in st.texts())


def test_ui_model_failure_is_a_warning_not_a_crash():
    def boom(t, w, n):
        raise RuntimeError("secret")
    with patched(ab, _generate_local=boom, _has=lambda m: True, _load_model=lambda n: None):
        st = _run(lambda st: st.clicked.add("Generate local summary"))
    warnings = [a[0] for a, _ in st.called("warning")]
    assert any("could not be created" in w for w in warnings) and all("secret" not in w for w in warnings)


def test_real_model_path_only_runs_when_asked():
    """Slow: downloads a large model. PowerShell: $env:RUN_SLOW_TESTS = "1"; python -m pytest tests/test_abstractive.py -v   (bash: RUN_SLOW_TESTS=1 python -m pytest ...)"""
    import os
    if not (os.environ.get("RUN_SLOW_TESTS") == "1" and is_available()):
        pytest.skip("set RUN_SLOW_TESTS=1 and install requirements-optional.txt to run this")
    r = abstractive_summary(TEXT, 60)
    assert r.text and r.model == ab.DEFAULT_MODEL
