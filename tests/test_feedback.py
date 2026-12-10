"""Thumbs up / down: session-only log, CSV safety, limits, and the buttons in the UI."""
import sys, pathlib, csv, io, os, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.feedback import HEADER, MAX_ENTRIES, FeedbackLog
from tests.ui_stub import FakeUpload, installed, run_app
from tests.sample_paper import SAMPLE
from core.validators import validate_upload

SHA = "a" * 64
CLOCK = lambda: "2026-11-22T10:00:00+00:00"


def _rows(log):
    return list(csv.reader(io.StringIO(log.to_csv())))


def test_record_replace_toggle_and_counts():
    log = FeedbackLog(CLOCK)
    assert log.record("summary", SHA, "p.pdf", "summary:250", "up") == "up" and log.current("summary", SHA, "summary:250") == "up"
    assert log.record("summary", SHA, "p.pdf", "summary:250", "down") == "down" and len(log) == 1       # replaced, not added
    assert log.record("summary", SHA, "p.pdf", "summary:250", "down") is None and len(log) == 0           # same rating again clears
    log.record("summary", SHA, "p.pdf", "summary:100", "up")
    log.record("answer", SHA, "p.pdf", "answer:1", "up")
    log.record("answer", "b" * 64, "q.pdf", "answer:1", "down")
    assert log.counts() == {"up": 2, "down": 1} and len(log) == 3


def test_csv_shape_and_content():
    log = FeedbackLog(CLOCK)
    log.record("summary", SHA, "p.pdf", "summary:250", "up")
    log.record("answer", SHA, "p.pdf", "answer:2", "down")
    rows = _rows(log)
    assert rows[0] == HEADER and rows[1] == ["2026-11-22T10:00:00+00:00", "summary", "p.pdf", "summary:250", "up"]
    assert rows[2][1:] == ["answer", "p.pdf", "answer:2", "down"] and len(rows) == 3
    assert _rows(FeedbackLog()) == [HEADER]                                                     # empty log: header only


def test_hostile_file_names_cannot_inject_spreadsheet_formulas_or_break_rows():
    log = FeedbackLog(CLOCK)
    for i, name in enumerate(['=HYPERLINK("http://evil","x").pdf', "+cmd|' /C calc'!A0", "-2+3", "@SUM(1+1)", "\t=1+1", "\r=1+1",
                              'a,"b"\nc.pdf', "x" * 5000]):
        log.record("summary", SHA, name, f"summary:{i}", "up")
    rows = _rows(log)
    assert all(len(r) == 5 for r in rows) and len(rows) == 9
    for r in rows[1:]:
        assert r[2][:1] not in ("=", "+", "-", "@") and len(r[2]) <= 121 and "\n" not in r[2] and "\r" not in r[2]
    assert "'=HYPERLINK" in rows[1][2]


def test_validation_of_kind_rating_item_and_paper_id():
    log = FeedbackLog(CLOCK)
    bad = [("other", SHA, "summary:1", "up"), ("summary", SHA, "summary:1", "meh"), ("summary", SHA, "answer:1", "up"),
           ("summary", SHA, "summary:", "up"), ("summary", SHA, "summary:a b", "up"), ("summary", SHA, "summary:" + "x" * 50, "up"),
           ("summary", SHA, "=1+1", "up"), ("summary", "zz", "summary:1", "up"), ("summary", "", "summary:1", "up"),
           ("summary", SHA, "summary:1\nx", "up"), ("answer", SHA, "summary:1", "up")]
    for kind, sha, item, rating in bad:
        try:
            log.record(kind, sha, "p", item, rating)
            raise AssertionError((kind, item, rating))
        except ValueError:
            pass
    assert len(log) == 0


def test_log_is_bounded_and_keeps_the_newest():
    log = FeedbackLog(CLOCK)
    for i in range(MAX_ENTRIES + 40):
        log.record("answer", SHA, "p", f"answer:{i}", "up")
    assert len(log) == MAX_ENTRIES and log.current("answer", SHA, "answer:0") is None
    assert log.current("answer", SHA, f"answer:{MAX_ENTRIES + 39}") == "up"


def test_entries_never_contain_paper_text_and_nothing_is_written_to_disk():
    before = set(os.listdir(tempfile.gettempdir()))
    log = FeedbackLog()
    log.record("summary", SHA, "p.pdf", "summary:250", "up")
    assert set(vars(log.entries()[0])) == {"time_utc", "kind", "paper", "item", "rating"}
    assert log.entries()[0].time_utc.endswith("+00:00")
    assert set(os.listdir(tempfile.gettempdir())) - before == set()


# ------------------------------------------------------------------ UI
def _run(setup=lambda st: None, text=SAMPLE):
    with installed() as st:
        st.uploads = [FakeUpload("p.txt", text.encode())]
        setup(st)
        assert run_app(ROOT, st) is None
        return st


def test_ui_thumbs_appear_under_the_summary_and_a_click_is_recorded():
    sha = validate_upload("p.txt", SAMPLE.encode()).sha256
    st = _run()
    keys = [k.get("key") for a, k in st.called("button")]
    assert f"fb_sum_{sha}_250_up" in keys and f"fb_sum_{sha}_250_down" in keys
    st = _run(lambda st: st.clicked.add(f"fb_sum_{sha}_250_up"))
    log = st.session_state.feedback
    assert log.current("summary", sha, "summary:250") == "up"
    # Real Streamlit runs button callbacks before the script, so the next run (or the same one) offers the download.
    st.clicked.clear()
    st.calls.clear()
    with installed(st):
        assert run_app(ROOT, st) is None
    assert [1 for a, k in st.called("download_button") if a[0] == "Download feedback (CSV)"]


def test_ui_feedback_download_appears_only_after_a_rating_and_matches_the_log():
    sha = validate_upload("p.txt", SAMPLE.encode()).sha256
    st = _run()
    assert not [1 for a, k in st.called("download_button") if a[0] == "Download feedback (CSV)"]
    from core.feedback import FeedbackLog

    def rated(st):
        log = FeedbackLog()
        log.record("summary", sha, "p.txt", "summary:250", "down")
        st.session_state.feedback = log
    st = _run(rated)
    data = [k["data"] for a, k in st.called("download_button") if a[0] == "Download feedback (CSV)"][0]
    assert data.splitlines()[0] == ",".join(HEADER) and "summary:250,down" in data
    assert any("0 helpful, 1 not helpful" in a[0].replace("\\", "") for a, _ in st.called("caption"))


def test_ui_the_selected_rating_is_highlighted():
    sha = validate_upload("p.txt", SAMPLE.encode()).sha256
    from core.feedback import FeedbackLog

    def rated(st):
        log = FeedbackLog()
        log.record("summary", sha, "p.txt", "summary:250", "up")
        st.session_state.feedback = log
    st = _run(rated)
    kinds = {k["key"]: k.get("type") for a, k in st.called("button") if k.get("key", "").startswith(f"fb_sum_{sha}_250")}
    assert kinds[f"fb_sum_{sha}_250_up"] == "primary" and kinds[f"fb_sum_{sha}_250_down"] == "secondary"


def test_ui_answers_get_thumbs_too():
    from core import qa
    from core.config import LIMITS
    from core.security import RateLimiter
    saved, lim, old = qa.gemini_generate, qa._global_limiter, os.environ.get("GEMINI_API_KEY")
    os.environ["GEMINI_API_KEY"] = "test-key-not-real"
    qa.gemini_generate = lambda s, p: "It was ResNet-50 [1]."
    qa._global_limiter = RateLimiter(LIMITS.qa_global_calls_per_hour, 3600)
    try:
        def ask(st):
            st.session_state.qa_consent = True
            st.text_inputs["Or ask your own question"] = "Which model was used?"
            st.clicked.add("Ask")
        st = _run(ask)
        keys = [k.get("key") for a, k in st.called("button")]
        assert any(k and k.startswith("fb_ans_") and k.endswith("_1_up") for k in keys)
    finally:
        qa.gemini_generate, qa._global_limiter = saved, lim
        os.environ.pop("GEMINI_API_KEY", None) if old is None else os.environ.__setitem__("GEMINI_API_KEY", old)
