"""Custom summary length (50 to 800 words)."""
import sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from core.config import LIMITS
from core.custom_summary import clamp_words, ensure_summary
from core.export import build_paper_markdown
from core.export_docx import build_paper_docx
from core.pipeline import analyze_document
from core.preprocess import clean_text, split_sentences
from core.validators import validate_upload
from tests.sample_paper import SAMPLE


def _a(text=SAMPLE):
    return analyze_document(validate_upload("p.txt", text.encode()))


def test_bounds_are_clamped_and_bad_input_is_rejected():
    assert (LIMITS.summary_min_words, LIMITS.summary_max_words) == (50, 800)
    assert clamp_words(10) == 50 and clamp_words(5000) == 800 and clamp_words(-3) == 50 and clamp_words("300") == 300
    for bad in ("abc", None, "", [1]):
        try:
            clamp_words(bad)
            raise AssertionError("should have raised")
        except ValueError:
            pass


def test_custom_summary_is_extractive_sized_and_cached():
    a = _a()
    source = " ".join(clean_text(SAMPLE).split())
    short, longer = ensure_summary(a, 60), ensure_summary(a, 300)
    assert 0 < len(short.split()) <= 70 < len(longer.split()) <= 330
    for part in split_sentences(short):
        assert part in source                                 # every sentence is copied from the paper
    assert ensure_summary(a, 60) is a.summaries[60]           # second call reuses the cache
    assert ensure_summary(a, 250) == a.summaries[250]         # presets are returned as they were


def test_cache_is_bounded_and_presets_are_never_evicted():
    a = _a()
    for n in range(50, 50 + 10 * (LIMITS.summary_custom_cache + 4), 10):
        ensure_summary(a, n)
    customs = [k for k in a.summaries if k not in LIMITS.summary_lengths]
    assert len(customs) <= LIMITS.summary_custom_cache
    assert all(k in a.summaries for k in LIMITS.summary_lengths)


def test_empty_or_tiny_paper_gives_empty_summary_without_error():
    a = _a("Abstract\n" + "Tiny words only. " * 40)        # long enough to read, but no sentence is usable
    assert ensure_summary(a, 200) == "" == a.summaries[200]
    a.sentences.clear()
    assert ensure_summary(a, 120) == ""


def test_exports_accept_a_custom_length():
    a = _a()
    n = 130
    ensure_summary(a, n)
    assert "about 130 words" in build_paper_markdown(a, n)
    assert build_paper_docx(a, n)[:2] == b"PK"


def test_largest_summary_on_a_big_paper_is_fast():
    big = "Abstract\n" + " ".join(f"Sentence about topic {w} describes a result with some measurable effect on outcomes." for w in
                                  ("alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu".split() * 120))
    a = _a(big)
    t = time.time()
    ensure_summary(a, 800)
    assert time.time() - t < 8
