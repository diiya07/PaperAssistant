"""Duplicate and version detection."""
import sys, pathlib, re, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.duplicates import MAX_PAPERS, SAME, find_related, shingles
from tests.sample_paper import SAMPLE
from tests.sample_papers import PAPER_B, PAPER_C
from tests.ui_stub import FakeUpload, installed, run_app

V2 = SAMPLE + "\n\n6. Appendix\nAdditional experiments on a second camera were run to confirm the main findings reported above in more detail than before.\n"
HALF = SAMPLE[: len(SAMPLE) // 2]


def kinds(papers):
    return [(r.a, r.b, r.kind) for r in find_related(papers)]


def test_identical_papers_are_the_same_and_different_papers_are_not_related():
    assert kinds([("a", SAMPLE), ("a2", SAMPLE)]) == [(0, 1, "same")]
    assert kinds([("a", SAMPLE), ("b", PAPER_B), ("c", PAPER_C)]) == []
    assert find_related([("a", SAMPLE), ("a2", SAMPLE)])[0].similarity == 1.0


def test_a_revised_or_partial_copy_is_recognised():
    assert kinds([("a", SAMPLE), ("v2", V2)])[0][2] in ("same", "version")
    got = find_related([("a", SAMPLE), ("half", HALF)])
    assert got and got[0].kind == "version"                              # half of a paper is contained in the whole
    reworded = SAMPLE.replace("convolutional neural network", "deep network").replace("accuracy", "precision")
    assert kinds([("a", SAMPLE), ("r", reworded)])[0][2] in ("same", "version")


def test_pairs_cover_every_combination_in_order():
    got = kinds([("a", SAMPLE), ("b", PAPER_B), ("a2", SAMPLE), ("b2", PAPER_B)])
    assert got == [(0, 2, "same"), (1, 3, "same")]


def test_short_empty_and_hostile_inputs():
    assert find_related([]) == [] and find_related([("a", SAMPLE)]) == []
    assert find_related([("a", ""), ("b", "")]) == [] and find_related([("a", "short text"), ("b", "short text")]) == []
    assert shingles("") == set() and shingles(None) == set()
    t = time.time()
    big = " ".join(f"word{i % 997} filler{i % 13} text{i % 101}" for i in range(150000))
    find_related([("a", big), ("b", big)] + [("x", "\x00" * 100000), ("y", "a b c d e f " * 50000)])
    assert time.time() - t < 20
    assert len(find_related([(f"p{i}", SAMPLE) for i in range(60)])) == MAX_PAPERS * (MAX_PAPERS - 1) // 2


def test_thresholds_are_sensible():
    assert 0.5 < SAME < 1


def _ui(files):
    with installed() as st:
        st.uploads = [FakeUpload(n, t.encode()) for n, t in files]
        assert run_app(ROOT, st) is None
        return st


def test_ui_warns_about_a_paper_loaded_twice_and_stays_quiet_otherwise():
    st = _ui([("a.txt", SAMPLE), ("a_copy.txt", SAMPLE + "\n")])
    assert len(st.session_state.analyses) in (1, 2)
    st2 = _ui([("a.txt", SAMPLE), ("a_v2.txt", V2)])
    warns = " ".join(a[0] for a, _ in st2.called("warning")).replace("\\", "")
    assert "a.txt and a_v2.txt" in warns and "of their text matches" in warns
    quiet = " ".join(a[0] for a, _ in _ui([("a.txt", SAMPLE), ("b.txt", PAPER_B)]).called("warning")).replace("\\", "")
    assert "of their text matches" not in quiet
    assert not [1 for a, _ in _ui([("a.txt", SAMPLE)]).called("warning") if "matches" in a[0]]


def test_ui_hostile_file_names_are_escaped_in_the_warning():
    st = _ui([("<img src=x onerror=alert(1)>.txt", SAMPLE), ("[x](http://evil.example).txt", V2)])
    for a, _ in st.called("warning"):
        assert not re.search(r"(?<!\\)<img", a[0]) and not re.search(r"(?<!\\)\]\(", a[0])
