"""Abstract / related work / discussion / limitations summaries appear only when present."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from core.preprocess import clean_text
from core.section_summaries import CORE_ORDER, DISPLAY_ORDER, label, shown_sections, summarize_all_sections
from core.sections import detect_sections, summarize_sections
from tests.sample_paper import SAMPLE

FILL = "The experiments used images of leaves from several crops collected by the research team. "
PAPER = ("Abstract\n" + FILL * 4 + "\n\n1. Introduction\n" + FILL * 5 + "\n\n2. Methodology\n" + FILL * 5 +
         "\n\n3. Results\n" + "The classifier reached high accuracy on the test images of every crop we studied. " * 5 +
         "\n\n4. Discussion\n" + "These findings suggest that transfer learning helps when labelled data is scarce. " * 5 +
         "\n\n5. Conclusion\n" + FILL * 5 + "\n")


def _secs(text):
    return detect_sections(clean_text(text))


def test_original_four_are_unchanged_when_no_optional_section_exists():
    secs = _secs("Introduction\n" + FILL * 5 + "\n\nMethodology\n" + FILL * 5 + "\n\nResults\n" + FILL * 5 +
                 "\n\nConclusion\n" + FILL * 5)
    assert summarize_all_sections(secs) == summarize_sections(secs)
    assert set(summarize_all_sections(secs)) == set(CORE_ORDER)


def test_sample_paper_gets_abstract_related_work_and_limitations():
    out = summarize_all_sections(_secs(SAMPLE))
    for canon in ("abstract", "related_work", "limitations"):
        assert out.get(canon), canon
    assert "discussion" not in out
    assert shown_sections(out) == [c for c in DISPLAY_ORDER if c in CORE_ORDER or out.get(c)]


def test_discussion_gets_its_own_box_and_results_stops_repeating_it():
    secs = _secs(PAPER)
    out = summarize_all_sections(secs)
    assert out["discussion"] and "transfer learning" in out["discussion"]
    assert "transfer learning" not in (out["results"] or "")
    assert "transfer learning" in (summarize_sections(secs)["results"] or "")       # old behaviour kept for old callers


def test_short_or_missing_sections_are_left_out():
    out = summarize_all_sections(_secs("Abstract\nVery short abstract only.\n\nIntroduction\n" + FILL * 5 +
                                       "\n\nMethodology\n" + FILL * 5))
    assert "abstract" not in out and "limitations" not in out and "discussion" not in out


def test_display_order_and_labels():
    assert DISPLAY_ORDER[0] == "abstract" and DISPLAY_ORDER[-1] == "conclusion"
    assert label("related_work") == "Related work" and label("odd_name") == "Odd Name"
    assert shown_sections({}) == list(CORE_ORDER)


def test_empty_input():
    assert all(v is None for v in summarize_all_sections(_secs("")).values())
