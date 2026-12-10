"""Hostile / broken PDFs through the REAL PyMuPDF path. Skipped if PyMuPDF is not installed."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import io
import pytest
fitz = pytest.importorskip("fitz")
from core.extractors import ExtractionError, extract_text
from core.validators import validate_upload
from tests.helpers import make_pdf
from tests.sample_paper import SAMPLE


def _extract(data: bytes, name="x.pdf"):
    return extract_text(validate_upload(name, data))


def test_valid_pdf_extracts_text():
    assert "PlantVillage" in _extract(make_pdf()).text


def test_garbage_with_pdf_header_fails_safely():
    with pytest.raises(ExtractionError):
        _extract(b"%PDF-1.7\n" + b"\x00\xff garbage " * 500)


def test_truncated_pdf_fails_safely_or_extracts_partial():
    try:
        assert _extract(make_pdf()[:1500]) is not None
    except ExtractionError:
        pass


def test_encrypted_pdf_is_rejected():
    from reportlab.pdfgen import canvas
    from reportlab.lib.pdfencrypt import StandardEncryption
    bio = io.BytesIO()
    c = canvas.Canvas(bio, encrypt=StandardEncryption("userpw", canPrint=1))
    c.drawString(40, 800, SAMPLE[:150]); c.save()
    with pytest.raises(ExtractionError):
        _extract(bio.getvalue())


def test_image_only_pdf_is_rejected_as_no_text():
    from reportlab.pdfgen import canvas
    bio = io.BytesIO(); c = canvas.Canvas(bio); c.rect(10, 10, 100, 100, fill=1); c.save()
    with pytest.raises(ExtractionError):
        _extract(bio.getvalue())


def test_page_limit_enforced():
    from core.config import LIMITS
    from reportlab.pdfgen import canvas
    bio = io.BytesIO(); c = canvas.Canvas(bio)
    for i in range(LIMITS.max_pdf_pages + 3):
        c.drawString(40, 800, f"Page {i} " + "words " * 40); c.showPage()
    c.save()
    with pytest.raises(ExtractionError):
        _extract(bio.getvalue())
