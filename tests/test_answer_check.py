"""Answer check: local support check of a model's answer against the excerpts it was shown."""
import sys, pathlib, os, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import qa
from core.answer_check import MAX_SENTENCES, SKIPPED, SUPPORTED, UNSUPPORTED, WEAK, check_answer
from core.config import LIMITS
from core.security import RateLimiter
from tests.sample_paper import SAMPLE
from tests.ui_stub import FakeUpload, installed, run_app

EX = ["The fine-tuned ResNet-50 reaches an accuracy of 96.4% on the held-out test set. We trained for 30 epochs.",
      "Farmers in rural regions often lack access to trained experts who can diagnose a sick plant quickly."]


def levels(answer, excerpts=EX):
    return [s.level for s in check_answer(answer, excerpts).sentences]


def test_supported_weak_and_unsupported_statements():
    c = check_answer("ResNet-50 reached an accuracy of 96.4% on the test set [1]. Tomatoes were the main crop studied in Brazil.", EX)
    assert [s.level for s in c.sentences] == [SUPPORTED, UNSUPPORTED]
    assert c.sentences[0].best_excerpt == 1 and c.sentences[0].overlap >= 0.6 and c.sentences[1].best_excerpt in (0, 1, 2)
    assert (c.supported, c.flagged, c.total) == (1, 1, 2) and "1 of 2" in c.summary
    assert check_answer("Farmers in rural regions often lack access to trained experts.", EX).sentences[0].best_excerpt == 2


def test_numbers_must_appear_in_the_excerpts_and_identifiers_do_not_count():
    assert levels("It was trained for 30 epochs [1].") == [SUPPORTED]
    wrong = check_answer("It was trained for 50 epochs [1].", EX).sentences[0]
    assert wrong.level == WEAK and wrong.missing_numbers == ["50"]                 # the 50 in "ResNet-50" is not a number
    pct = check_answer("The model reached 96.4% accuracy and 99.1% recall on the test set.", EX).sentences[0]
    assert pct.level == WEAK and pct.missing_numbers == ["99.1%"]
    assert check_answer("ResNet-50 reaches 96.4% accuracy on the held-out test set.", EX).sentences[0].level == SUPPORTED


def test_quoted_text_must_appear_word_for_word():
    ok = check_answer('The paper says the "held-out test set" was used for ResNet-50 accuracy.', EX).sentences[0]
    bad = check_answer('The authors say the method "revolutionises global farming" for ResNet-50 accuracy.', EX).sentences[0]
    assert ok.missing_quotes == [] and bad.missing_quotes == ["revolutionises global farming"] and bad.level in (WEAK, UNSUPPORTED)


def test_boilerplate_short_and_empty_inputs():
    assert levels("The provided excerpts do not answer this.") == [SKIPPED]
    assert levels("Yes.") == [SKIPPED] and levels("") == [] and levels("   ") == []
    c = check_answer("The provided excerpts do not answer this.", EX)
    assert c.total == 0 and c.summary == "Nothing to check."
    assert check_answer("ResNet-50 reached an accuracy of 96.4% on the test set.", []).sentences[0].level == UNSUPPORTED
    assert check_answer(None, None).total == 0


def test_all_supported_summary_and_citation_markers_are_ignored():
    c = check_answer("ResNet-50 reached an accuracy of 96.4% on the held-out test set [1][2].", EX)
    assert c.flagged == 0 and c.summary.startswith("All 1 statement")
    assert "[1]" not in c.sentences[0].text


def test_hostile_and_huge_input_is_bounded_and_fast():
    t = time.time()
    c = check_answer("Sentence number one is about leaves and plants. " * 20000, EX * 200)
    assert len(c.sentences) <= MAX_SENTENCES
    for text in ("9" * 100000, '"' * 50000, "[1]" * 50000, "a. " * 50000, "\x00" * 1000, "%" * 20000):
        check_answer(text, EX)
    assert time.time() - t < 15
    assert check_answer("<img src=x onerror=alert(1)> reached 5% accuracy on test sets.", EX).sentences[0].text.startswith("<img")   # plain data; the UI escapes it


# ------------------------------------------------------------------ UI
def _ask(reply):
    saved, lim, old = qa.gemini_generate, qa._global_limiter, os.environ.get("GEMINI_API_KEY")
    os.environ["GEMINI_API_KEY"] = "test-key-not-real"
    qa.gemini_generate = lambda s, p: reply
    qa._global_limiter = RateLimiter(LIMITS.qa_global_calls_per_hour, 3600)
    try:
        with installed() as st:
            st.uploads = [FakeUpload("p.txt", SAMPLE.encode())]
            st.session_state.qa_consent = True
            st.text_inputs["Or ask your own question"] = "What accuracy did ResNet-50 reach?"
            st.clicked.add("Ask")
            assert run_app(ROOT, st) is None
            return st
    finally:
        qa.gemini_generate, qa._global_limiter = saved, lim
        os.environ.pop("GEMINI_API_KEY", None) if old is None else os.environ.__setitem__("GEMINI_API_KEY", old)


def test_ui_shows_the_check_and_flags_what_is_not_in_the_excerpts():
    st = _ask("ResNet-50 reached 96.4% accuracy [1]. It was also tested on 12000 images of wheat from Japan.")
    caps = " ".join(a[0] for a, _ in st.called("caption")).replace("\\", "")
    assert "Answer check:" in caps and "little or no matching text" in caps
    assert any(a[0] == "Check this answer against the excerpts" for a, _ in st.called("expander"))
    shown = " ".join(t for _, t in st.texts()).replace("\\", "")
    assert "\u26a0" in shown or "\u2753" in shown and "12000" in caps


def test_ui_hostile_answer_text_is_escaped_in_the_check():
    import re
    st = _ask("<img src=x onerror=alert(1)> [click](http://evil.example) ResNet-50 reached 96.4% accuracy on the test set.")
    for m, t in st.texts():
        assert not re.search(r"(?<!\\)<img", t) and not re.search(r"(?<!\\)\]\(", t), (m, t[:80])
