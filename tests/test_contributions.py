"""Contributions extractor: normal, empty/short, hostile and size-limit cases."""
import sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from core.contributions import MAX_ITEMS, find_contributions
from core.preprocess import clean_text
from core.sections import detect_sections
from tests.sample_paper import SAMPLE


def _find(text):
    return find_contributions(detect_sections(clean_text(text)))


LISTED = """Abstract
Neural ranking is slow and expensive for large search engines today. We study how to make it cheaper.

1. Introduction
Search engines need fast ranking. The main contributions of this paper are as follows:
\u2022 We propose a distilled ranker that is ten times faster than the baseline model.
\u2022 We release a new benchmark of 5,000 queries with graded relevance labels
  collected from real users.
(iii) We show that the ranker transfers to three other domains without retraining.
In the future we plan to propose a multilingual version of the method.
We present the results in Table 2.

2. Related Work
Smith et al. propose a different ranker that relies on much larger models than ours.
"""


def test_sample_paper_contributions():
    got = _find(SAMPLE)
    texts = [c.text for c in got]
    assert any("we propose a convolutional neural network" in t for t in texts)
    assert any("three contributions" in t for t in texts)
    assert {c.section for c in got} <= {"Abstract", "Introduction", "Conclusion", "Discussion"}


def test_bullet_list_after_a_lead_in_is_read_and_noise_is_skipped():
    got = [c.text for c in _find(LISTED)]
    assert any(t.startswith("We propose a distilled ranker") for t in got)
    assert any("graded relevance labels collected from real users" in t for t in got)     # wrapped item is joined
    assert any("transfers to three other domains" in t for t in got)
    assert not any("multilingual" in t for t in got)             # future work
    assert not any("Table 2" in t for t in got)                  # "we present the results"
    assert not any("Smith" in t for t in got)                    # related work is not scanned
    assert not any(t.endswith(":") for t in got)                 # the bare lead-in sentence is not listed


def test_empty_short_and_unmatched_input():
    assert _find("") == [] and _find("Too short.") == []
    assert _find("Abstract\n" + "The weather was mild and the results were modest across all of the sites. " * 5) == []


def test_text_without_headings_is_still_scanned():
    got = _find("In this paper we propose a lightweight method for detecting plant diseases from leaf photos. " * 1
                + "Other sentences follow here and say nothing about contributions at all in this part.")
    assert len(got) == 1 and got[0].section == "Text"


def test_limits_and_duplicates():
    topics = ["glacier melt", "protein folding", "traffic routing", "speech synthesis", "crop yield", "bridge safety",
              "ocean currents", "fraud detection", "battery ageing", "tax compliance", "bird migration", "wind forecasting"]
    many = "Abstract\n" + " ".join(f"We propose a new approach to {t} based on a different technique." for t in topics)
    assert len(_find(many)) == MAX_ITEMS
    same = "Abstract\n" + "We propose a novel pipeline for leaf disease detection. " * 5 + "Another unrelated sentence here is long enough to count."
    assert len(_find(same)) == 1


def test_hostile_and_huge_inputs_stay_fast():
    start = time.time()
    for text in ("We propose " * 40000, "Our contributions are as follows:\n" + "\u2022 \n" * 40000,
                 ("We propose a thing. " * 60 + "\n") * 600, "(i) " * 100000, "x" * 400000):
        _find(text)
    assert time.time() - start < 15
    got = _find("Abstract\n<img src=x onerror=alert(1)> We propose a <b>bold</b> new method for plant disease detection here.")
    assert got and "<img" in got[0].text           # kept as plain text: the UI escapes it (see test_ui_smoke)
