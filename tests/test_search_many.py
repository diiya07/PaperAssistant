"""Search across all loaded papers."""
import sys, pathlib, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.search import build_index
from core.search_many import MAX_TOTAL, PER_PAPER, search_many
from tests.sample_paper import SAMPLE
from tests.sample_papers import PAPER_B, PAPER_C

IDX = lambda name, text: (name, build_index(text))


def test_hits_from_several_papers_are_labelled_and_interleaved():
    hits = search_many([IDX("a.txt", SAMPLE), IDX("b.txt", PAPER_B), IDX("c.txt", PAPER_C)], "accuracy")
    assert hits and {h.paper for h in hits} >= {1, 2}
    assert all(h.name == ["a.txt", "b.txt", "c.txt"][h.paper - 1] and h.hit.parts for h in hits)
    first_papers = [h.paper for h in hits[:3]]
    assert len(set(first_papers)) > 1                                   # equal scores alternate instead of listing paper 1 first
    for h in hits:
        assert "accuracy" in "".join(t for t, _ in h.hit.parts).lower()


def test_no_paper_fills_the_list_and_totals_are_capped():
    text = " ".join(f"Sentence number {i} mentions the keyword leaves in a long enough sentence about plants." for i in range(200))
    hits = search_many([IDX("big", text), IDX("small", "Only one sentence about leaves appears in this short paper text here.")], "leaves")
    assert sum(h.paper == 1 for h in hits) <= PER_PAPER and any(h.paper == 2 for h in hits)
    many = search_many([IDX(f"p{i}", text) for i in range(10)], "leaves")
    assert len(many) <= MAX_TOTAL


def test_empty_short_and_unmatched_queries():
    idx = [IDX("a", SAMPLE), IDX("b", PAPER_B)]
    for q in ("", "   ", "a", "zzzzqqqq nothing", "!!!"):
        assert search_many(idx, q) == []
    assert search_many([], "accuracy") == [] and search_many([("x", [])], "accuracy") == []


def test_hostile_queries_and_huge_papers_are_safe():
    idx = [IDX("a", SAMPLE)]
    t = time.time()
    for q in ("(" * 100, "[a-z" * 50, ".*" * 50, "\\", "a|b|c|d|e|f|g", "%s%s", "x" * 5000, "\x00\x01"):
        search_many(idx, q)
    big = IDX("big", " ".join(f"Sentence {i} about leaves and plants and crops." for i in range(60000)))
    search_many([big, big], "leaves plants")
    assert time.time() - t < 15
