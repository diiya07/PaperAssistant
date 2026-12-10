"""Regression tests over every bundled corpus paper: each must be analysed without errors and match expectations.

TUNED      - papers the rules were developed on.
HELD-OUT 1 - written after tuning; used for the first honest generalisation estimate, then fixed against.
HELD-OUT 2 - harder styles; same procedure.
Add your own failing paper here (text + expectations) whenever you find a miss, then fix the rule.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from core.pipeline import analyze_document
from core.validators import validate_upload
from tests.corpus import CORPUS
from tests.corpus_check import check
from tests.corpus_heldout import HELDOUT
from tests.corpus_heldout2 import HELDOUT2

ALL = CORPUS + HELDOUT + HELDOUT2


def _failures():
    out = {}
    for c in ALL:
        a = analyze_document(validate_upload(c["name"] + ".txt", c["text"].encode()))
        bad = check(a, c["expect"])
        if bad:
            out[c["name"]] = bad
    return out


def test_every_corpus_paper_matches_expectations():
    assert _failures() == {}


def test_corpus_size_and_variety():
    assert len(ALL) >= 24 and len({c["name"] for c in ALL}) == len(ALL)


def test_corpus_samples_on_disk_match_the_tests():
    folder = pathlib.Path(__file__).resolve().parents[1] / "samples" / "corpus"
    for c in ALL:
        assert (folder / f"{c['name']}.txt").read_text(encoding="utf-8") == c["text"], c["name"]
