"""Section labels and cited / closest flags for Q&A excerpts."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from core import qa
from core.config import LIMITS
from core.pipeline import analyze_document
from core.qa_sources import build_sources, parse_citations, section_of
from core.security import RateLimiter
from core.validators import validate_upload
from tests.sample_paper import SAMPLE

A = analyze_document(validate_upload("p.txt", SAMPLE.encode()))


def setup_function(_=None):
    qa._global_limiter = RateLimiter(LIMITS.qa_global_calls_per_hour, 3600)


def test_parse_citations_keeps_only_existing_numbers():
    assert parse_citations("Yes [1] and also [3]. See [2][2].", 3) == {1, 2, 3}
    assert parse_citations("Made up [99] and [0] and [-1] and [x].", 3) == set()
    assert parse_citations("", 3) == set() and parse_citations(None, 3) == set()


def test_section_label_is_found_for_text_inside_a_section():
    assert section_of("We used the PlantVillage dataset, which contains more than fifty thousand", A.section_text) == "Methodology"
    assert section_of("   ", A.section_text) == "Paper text" and section_of("text not in the paper", A.section_text) == "Paper text"
    assert section_of("anything", []) == "Paper text"


def test_flags_cited_and_closest():
    ex = ["The fine-tuned ResNet-50 reaches an accuracy of 96.4% on the held-out test set.",
          "Farmers in rural regions often lack access to trained experts who can diagnose a sick plant quickly."]
    src = build_sources(ex, "ResNet-50 reached an accuracy of 96.4% [2].", A.section_text)
    assert [s.number for s in src] == [1, 2]
    assert src[0].closest and not src[0].cited and src[1].cited and not src[1].closest
    assert src[0].section == "Results" and src[1].section == "Introduction"


def test_unrelated_answer_marks_nothing_as_closest_and_empty_input_is_safe():
    src = build_sources(["Plants get sick every year."], "zzz qqq www", A.section_text)
    assert not src[0].closest and not src[0].cited
    assert build_sources([], "answer") == [] and build_sources(["x"], "")[0].number == 1


def test_answer_question_returns_sources_and_prompt_asks_for_numbers():
    seen = {}

    def fake(system, prompt):
        seen["system"] = system
        return "The accuracy was 96.4% [1]. Invented [42]."
    res = qa.answer_question("What accuracy did ResNet-50 achieve?", A.body_text, None, fake, section_text=A.section_text)
    assert "[2]" in seen["system"] and "Never invent a number" in seen["system"]
    assert res.sources and all(s.section for s in res.sources)
    assert [s.number for s in res.sources if s.cited] == [1]
    assert "".join(s.text for s in res.sources) == "".join(res.excerpts)


def test_old_call_without_section_text_still_works():
    res = qa.answer_question("What accuracy did ResNet-50 achieve?", A.body_text, None, lambda s, p: "96.4%")
    assert res.sources and {s.section for s in res.sources} == {"Paper text"}
