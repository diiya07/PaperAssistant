"""Structure checklist."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from core.gaps import Gaps, find_gaps
from core.preprocess import clean_text
from core.quality import checklist_summary, quality_checklist
from core.sections import detect_sections
from tests.sample_paper import SAMPLE


def _check(text):
    t = clean_text(text)
    s = detect_sections(t)
    return {i.key: i for i in quality_checklist(s, find_gaps(t, s), t)}


def test_complete_paper_has_all_five_parts():
    got = _check(SAMPLE)
    assert list(got) == ["abstract", "method", "results", "limitations", "references"]
    assert all(i.found for i in got.values())
    assert checklist_summary(list(got.values())) == "5 of 5 standard parts found"


def test_missing_parts_are_flagged_with_a_plain_reason():
    text = ("Abstract\n" + "We study plant disease detection with deep learning on leaf images today. " * 4 +
            "\n\n1. Introduction\n" + "Plants get sick and farmers lose crops every single year. " * 6)
    got = _check(text)
    assert got["abstract"].found and not got["method"].found and not got["results"].found
    assert not got["limitations"].found and not got["references"].found
    assert "No method section" in got["method"].detail


def test_limitations_mentioned_in_text_without_a_section():
    text = ("Abstract\n" + "We study plant disease detection with deep learning on leaf images today. " * 4 +
            "\n\n1. Methodology\n" + "We trained a model on images. " * 12 +
            "A limitation of this study is that all images came from a single site. " +
            "\n\n2. Results\n" + "The model reached high accuracy on the held out data set. " * 6)
    got = _check(text)
    assert got["limitations"].found and "no section of their own" in got["limitations"].detail


def test_reference_markers_without_a_list_are_not_counted_as_a_list():
    got = _check("Plain essay text mentions earlier work [1], more work [2] and again [3] without any list at the end. " * 3)
    assert not got["references"].found and "[1]" in got["references"].detail


def test_empty_and_hostile_input():
    empty = {i.key: i for i in quality_checklist(detect_sections(""), Gaps(), "")}
    assert not any(i.found for i in empty.values()) and len(empty) == 5
    assert len(_check("[1]" * 200000 + "\n" + "References\n" + "x" * 100000)) == 5
