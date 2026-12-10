"""Rule-based gap hints: each rule, the not-applicable cases, hostile input, exports and the Gaps tab."""
import sys, pathlib, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dataclasses import replace
from core.export import build_paper_markdown, build_paper_report
from core.export_docx import build_paper_docx
from core.gap_hints import MAX_HINTS, GapHint, combined_gaps, find_gap_hints, is_empirical, sample_size
from core.gaps import Gaps
from core.key_info import KeyInfo
from core.pipeline import analyze_document
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.ui_stub import FakeUpload, installed, run_app

FILL = "The experiments were run on a workstation and the images were resized before training. " * 4
STUDY = dict(study_type="Experimental study", metric_values=[("accuracy", "90%")])


def _keys(text=FILL, gaps=Gaps(), **ki):
    return [h.key for h in find_gap_hints(text, KeyInfo(**{**STUDY, **ki}), gaps)]


def test_sample_size_reads_digits_words_and_multipliers():
    cases = {"1,240 patients": 1240, "twelve teachers": 12, "fifty thousand reviews": 50000, "30 trees": 30,
             "two hundred students": 200, "1.2 million users": 1200000, "20k images": 20000, "96 undergraduate students": 96}
    for text, n in cases.items():
        assert sample_size(text) == n, text
    assert sample_size(None) is None and sample_size("many people") is None and sample_size("") is None


def test_each_rule_fires_on_its_own_trigger():
    assert "one_dataset" in _keys(datasets=["PlantVillage"]) and "one_dataset" not in _keys(datasets=["A", "B"])
    assert "small_sample" in _keys(sample="24 patients") and "small_sample" not in _keys(sample="240 patients")
    assert "narrow_metrics" in _keys(metrics=["accuracy"]) and "narrow_metrics" not in _keys(metrics=["accuracy", "F1"])
    assert "no_stats" in _keys() and "no_stats" not in _keys(FILL + " Results were significant (p < 0.05).")
    assert "no_stats" not in _keys(FILL + " We report mean accuracy with standard deviation over runs.")
    assert "no_baseline" in _keys(datasets=["A", "B"]) and "no_baseline" not in _keys(FILL + " We compare with a baseline.", datasets=["A", "B"])
    prop = dict(study_type="Method / system proposal", datasets=["A"], models=["CNN"])
    assert "no_ablation" in _keys(**prop) and "no_ablation" not in _keys(FILL + " An ablation study follows.", **prop)
    assert "no_error_analysis" in _keys(datasets=["A"]) and "no_error_analysis" not in _keys(FILL + " A confusion matrix is shown.", datasets=["A"])
    assert "no_code_data" in _keys() and "no_code_data" not in _keys(FILL + " Code is available at github.com/x/y.")
    assert "no_limitations" in _keys() and "no_limitations" not in _keys(gaps=Gaps(limitations=["Only one site."], source="stated sections"))


def test_papers_that_are_not_experiments_get_no_hints():
    for st_type in ("Literature survey / review", "Theoretical / mathematical", "Case study / report", "Qualitative study", None):
        assert find_gap_hints(FILL, KeyInfo(study_type=st_type), Gaps()) == [], st_type
    assert "small_sample" not in _keys(study_type="Qualitative study", sample="12 teachers", metric_values=[("a", "1")])
    assert "no_baseline" not in _keys(study_type="Randomised controlled trial", datasets=["A", "B"])
    assert "no_ablation" not in _keys(study_type="Survey (questionnaire)", models=["OLS"], datasets=["A"])
    assert not is_empirical(KeyInfo()) and is_empirical(KeyInfo(metric_values=[("a", "1")]))


def test_short_text_and_output_limits():
    assert find_gap_hints("short", KeyInfo(**STUDY), Gaps()) == []
    many = find_gap_hints(FILL, KeyInfo(**STUDY, datasets=["A"], models=["M"], sample="5 users", metrics=["accuracy"]), Gaps(), [1])
    assert 0 < len(many) <= MAX_HINTS and len({h.key for h in many}) == len(many)


def test_hostile_and_huge_text_is_fast_and_hints_are_plain_data():
    t = time.time()
    for text in ("github.com " * 40000, "p < 0.05 " * 50000, "ablat" * 80000, "x" * 400000, "\x00" * 1000 + FILL):
        find_gap_hints(text, KeyInfo(**STUDY, datasets=["<img src=x>"]), Gaps())
    assert time.time() - t < 10
    h = find_gap_hints(FILL, KeyInfo(**STUDY, datasets=["<img src=x onerror=alert(1)>"]), Gaps())[0]
    assert h.key == "one_dataset" and "<img" in h.evidence            # stored as plain text; every output escapes it


def test_combined_structure():
    c = combined_gaps(["l"], ["f"], [GapHint("k", "t", "e")])
    assert c == {"stated_limitations": ["l"], "future_work": ["f"], "hints": [GapHint("k", "t", "e")]}


def test_pipeline_and_exports_carry_the_hints():
    a = analyze_document(validate_upload("p.txt", SAMPLE.encode()))
    assert a.gap_hints and all(isinstance(h, GapHint) for h in a.gap_hints)
    md = build_paper_markdown(a, 250)
    assert "## Possible gaps to check (rule-based)" in md and a.gap_hints[0].text.split(".")[0][:20] in md
    assert build_paper_report(a, 250)[:4] == b"%PDF" and build_paper_docx(a, 250)[:2] == b"PK"
    evil = replace(a, gap_hints=[GapHint("x", "![i](http://e/x.png) <b>t</b>", "`code` [l](javascript:x)")])
    md2 = build_paper_markdown(evil, 250)
    assert "![i]" not in md2 and "<b>" not in md2 and "`code`" not in md2
    none = replace(a, gap_hints=[])
    assert "Possible gaps to check" not in build_paper_markdown(none, 250)


def test_gaps_tab_shows_stated_and_hints_and_escapes_paper_values():
    text = SAMPLE.replace("PlantVillage", "<img src=x onerror=alert(1)>")
    with installed() as st:
        st.uploads = [FakeUpload("p.txt", text.encode())]
        assert run_app(ROOT, st) is None
        texts = [t for _, t in st.texts()]
    joined = " ".join(texts)
    assert "Possible gaps to check" in joined and "Stated limitations" in joined
    import re
    assert not [t for t in texts if re.search(r"(?<!\\)<img", t)]


def test_gaps_tab_with_no_stated_gaps_shows_hints_for_experiments_and_a_clear_message_for_essays():
    essay = "Abstract\n" + "This essay discusses the history of farming and village culture in several regions of the world. " * 12
    for text, expected in (("Abstract\n" + FILL * 6, "No significance test"), (essay, "No hints for this paper")):
        with installed() as st:
            st.uploads = [FakeUpload("p.txt", text.encode())]
            assert run_app(ROOT, st) is None
            joined = " ".join(t for _, t in st.texts())
        assert "Possible gaps to check" in joined and "No limitations or future-work statements" in joined and expected in joined
