"""Import panel in the sidebar: success, refusal messages, rate limit, and escaping of error text."""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import fetch
from core.fetch import FetchError, FetchedFile
from core.config import LIMITS
from tests.sample_paper import SAMPLE
from tests.ui_stub import installed, run_app

LABEL = "arXiv ID, DOI or link"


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


def _text_pdf_bytes():
    """A tiny but real text file stands in for the download: the app treats imported bytes like an upload."""
    return SAMPLE.encode()


def test_successful_import_is_analysed_like_an_upload():
    calls = []

    def fake(source, **kw):
        calls.append((source, kw))
        return FetchedFile("arxiv_1706.03762.txt", _text_pdf_bytes(), "https://arxiv.org/pdf/1706.03762")
    with patched(fetch, fetch_pdf=fake):
        with installed() as st:
            st.text_inputs[LABEL] = "1706.03762"
            st.clicked.add("Import")
            assert run_app(ROOT, st) is None
            analyses = st.session_state.analyses
            assert len(analyses) == 1 and list(analyses.values())[0].name == "arxiv_1706.03762.txt"
    assert calls[0][0] == "1706.03762" and calls[0][1]["session_limiter"] is not None


def test_refusals_show_a_plain_escaped_warning_and_nothing_is_analysed():
    evil = "<img src=x onerror=alert(1)> [x](http://evil.example)"

    def refuse(source, **kw):
        raise FetchError("That site is not on the list. " + evil)
    with patched(fetch, fetch_pdf=refuse):
        with installed() as st:
            st.text_inputs[LABEL] = "https://evil.example/x.pdf"
            st.clicked.add("Import")
            assert run_app(ROOT, st) == "stop"                       # welcome screen: nothing was added
            shown = [a[0] for a, _ in st.called("warning")]
            assert shown and "<img" not in shown[0].replace("\\<", "") and "](http" not in shown[0].replace("\\]", "")


def test_unexpected_errors_never_leak_details():
    def crash(source, **kw):
        raise RuntimeError("secret internal detail")
    with patched(fetch, fetch_pdf=crash):
        with installed() as st:
            st.text_inputs[LABEL] = "1706.03762"
            st.clicked.add("Import")
            run_app(ROOT, st)
            errs = [a[0] for a, _ in st.called("error")]
            assert errs and "secret" not in errs[0] and "upload it instead" in errs[0]


def test_no_click_means_no_network_call_and_real_limits_are_wired():
    calls = []
    with patched(fetch, fetch_pdf=lambda *a, **k: calls.append(1)):
        with installed() as st:
            st.text_inputs[LABEL] = "1706.03762"
            run_app(ROOT, st)
            assert not calls
            assert st.session_state.fetch_limiter.max_calls == LIMITS.fetch_session_per_hour
    with installed() as st:
        run_app(ROOT, st)
        field = [k for a, k in st.called("text_input") if a[0] == LABEL][0]
        assert field["max_chars"] == LIMITS.fetch_max_source_chars
