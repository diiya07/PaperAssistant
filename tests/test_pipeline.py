import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pytest
from core.extractors import ExtractionError
from core.pipeline import analyze_document
from core.validators import validate_upload
from tests.helpers import make_docx
from tests.sample_paper import SAMPLE


def _check(a):
    assert a.has_sections and a.word_count > 300
    assert set(a.summaries) == {100, 250, 500}
    assert len(a.summaries[100].split()) < len(a.summaries[250].split())
    assert "PlantVillage" in a.key_info.datasets
    assert a.gaps.limitations and a.gaps.future_work


def test_txt_end_to_end():
    _check(analyze_document(validate_upload("p.txt", SAMPLE.encode())))


def test_docx_end_to_end():
    _check(analyze_document(validate_upload("p.docx", make_docx())))


def test_nearly_empty_text_is_rejected():
    with pytest.raises(ExtractionError):
        analyze_document(validate_upload("p.txt", b"too short to analyse"))


def test_unstructured_text_still_summarises():
    body = " ".join(f"Sentence number {i} discusses neural network training on image data in some detail." for i in range(60))
    a = analyze_document(validate_upload("flat.txt", body.encode()))
    assert not a.has_sections and a.summaries[100]
