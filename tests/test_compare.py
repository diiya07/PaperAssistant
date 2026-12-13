import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pytest
from core.compare import compare_papers, similarity_band
from core.config import LIMITS
from core.pipeline import analyze_document
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.sample_papers import PAPER_B, PAPER_C


def _a(text):
    return analyze_document(validate_upload("p.txt", text.encode()))


A, B, C = _a(SAMPLE), _a(PAPER_B), _a(PAPER_C)


def test_similarity_ranks_related_papers_higher():
    c = compare_papers([A, B, C])
    s = c.similarity
    assert all(abs(s[i][i] - 1) < 1e-6 for i in range(3))
    assert s[0][2] > s[0][1] and s[0][2] > s[1][2]
    assert c.most_similar[:2] == (0, 2)


def test_overlap_shared_and_unique():
    c = compare_papers([A, C])
    assert "PlantVillage" in c.overlap["Datasets"].shared_all
    assert "ResNet-50" in c.overlap["Models / algorithms"].unique[0]
    assert "VGG-16" in c.overlap["Models / algorithms"].unique[1]


def test_partial_overlap_with_three_papers():
    c = compare_papers([A, B, C])
    names = {item: owners for item, owners in c.overlap["Datasets"].partial}
    assert names.get("PlantVillage") == [0, 2]


def test_metric_table_and_opportunities():
    c = compare_papers([A, C])
    acc = next(r for r in c.metric_rows if r["Metric"].lower() == "accuracy")
    assert acc[c.labels[0]].startswith("96.4%") and acc[c.labels[1]].startswith("94.2%")
    assert c.opportunities and any("VGG-16" in o or "ResNet-50" in o for o in c.opportunities)
    assert c.future_work


def test_overview_has_one_column_per_paper():
    c = compare_papers([A, B])
    assert all(set(c.labels) <= set(r) for r in c.overview)
    assert c.overview[0][c.labels[0]] == "p"


def test_paper_count_limits():
    with pytest.raises(ValueError):
        compare_papers([A])
    with pytest.raises(ValueError):
        compare_papers([A] * (LIMITS.max_files + 1))


def test_similarity_band():
    assert similarity_band(0.6) == "high" and similarity_band(0.3) == "moderate" and similarity_band(0.1) == "low"


def test_no_nonsense_suggestions_for_unrelated_papers():
    c = compare_papers([A, B])                     # vision vs text
    assert not any("IMDb" in o or "PlantVillage" in o for o in c.opportunities)


def test_head_to_head_idea_for_same_dataset():
    c = compare_papers([A, C])
    assert any("head-to-head" in o and "PlantVillage" in o for o in c.opportunities)


def test_related_work_methods_are_not_counted():
    assert "SVM" not in A.key_info.models          # SVM only appears in A's related-work section


def test_title_does_not_swallow_author_line():
    assert B.key_info.title == "Transformer-Based Sentiment Classification of Movie Reviews"
    assert C.key_info.title == "Comparing VGG-16 and Lightweight Networks for Crop Disease Recognition"
    assert B.key_info.authors == ["Meera Iyer", "Karan Patel"]


def test_overview_rows_and_metric_rows_follow_the_papers():
    ml = compare_papers([A, C])
    assert "Sample" not in [r["Aspect"] for r in ml.overview]                      # neither paper states a sample
    aspects = [r["Aspect"] for r in compare_papers([A, B]).overview]
    assert "Sample" in aspects and aspects[0] == "Title"
    acc = next(r for r in ml.metric_rows if r["Metric"].lower() == "accuracy")
    assert acc[ml.labels[0]].startswith("96.4%") and acc[ml.labels[1]].startswith("94.2%")


def test_papers_are_named_after_the_uploaded_file():
    from core.paper_name import paper_title
    assert paper_title("deep_learning_plants.pdf") == "deep_learning_plants" and paper_title("notes") == "notes"
    from dataclasses import replace
    a, b = replace(A, name="deep_learning_plants.pdf"), replace(C, name="crop_vgg.docx")
    c = compare_papers([a, b])
    assert c.labels == ["deep_learning_plants", "crop_vgg"] and c.overview[0]["crop_vgg"] == "crop_vgg"
    assert c.names == ["deep_learning_plants.pdf", "crop_vgg.docx"]


def test_key_differences_and_exact_metric_gaps():
    c = compare_papers([A, C])
    assert c.key_differences and c.key_differences[0].startswith("Closest pair")
    gap = next(n for n in c.metric_notes if n.lower().startswith("accuracy"))
    assert "96.4%" in gap and "94.2%" in gap and "2.2 percentage points" in gap and "Same dataset" in gap
    assert any("indicative only" in n for n in compare_papers([A, B]).metric_notes)      # no shared dataset: said so


def test_shared_terms_prefer_phrases_over_their_words():
    from core.compare import _dedupe_terms
    assert _dedupe_terms(["neural", "neural network", "network", "accuracy"]) == ["neural network", "accuracy"]
