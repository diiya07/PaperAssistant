import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import io
from dataclasses import replace
from pypdf import PdfReader
from core.compare import compare_papers
from core.export import build_comparison_report, build_paper_report, pdf_safe
from core.pipeline import analyze_document
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.sample_papers import PAPER_C


def _a(text, name="p.txt"):
    return analyze_document(validate_upload(name, text.encode()))


A, C = _a(SAMPLE), _a(PAPER_C)


def _text(pdf: bytes) -> str:
    assert pdf.startswith(b"%PDF")
    return " ".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(pdf)).pages)


def test_paper_report_contents():
    t = _text(build_paper_report(A, 250))
    for needle in ("Deep Learning for Early Plant Disease", "PlantVillage", "Research gaps", "Limitations", "ResNet-50"):
        assert needle in t


def test_comparison_report_contents():
    c = compare_papers([A, C])
    t = _text(build_comparison_report(c))
    assert "Paper comparison" in t and c.labels[0] in t and c.labels[1] in t and "head-to-head" in t


def test_markup_injection_is_neutralised():
    evil = '<img src="file:///etc/passwd"/> <b>bold</b> <font color="red">x</font> </para><a href="http://x">l</a>'
    a = replace(A, name="evil.txt", key_info=replace(A.key_info, title=evil, problem=evil,
                                                      findings=[evil], datasets=[evil], authors=[evil]))
    t = _text(build_paper_report(a, 100))
    assert '<img src="file:///etc/passwd"/>' in t.replace("\n", " ")     # printed literally, not executed
    assert "root:x:" not in t                                           # no local file was read
    c = replace(compare_papers([A, C]), names=[evil, evil])
    assert "<img" in _text(build_comparison_report(c))


def test_long_unbreakable_token_does_not_crash():
    a = replace(A, key_info=replace(A.key_info, datasets=["X" * 5000]))
    assert build_paper_report(a, 100).startswith(b"%PDF")


def test_pdf_safe_mapping():
    assert pdf_safe("\u03b1 \u2265 0.5") == "alpha >= 0.5"
    assert pdf_safe("ok \U0001F600 end") == "ok ? end"
    assert pdf_safe("a\x00b\x07c") == "abc"
    assert pdf_safe("caf\u00e9 \u201cquoted\u201d") == "caf\u00e9 \u201cquoted\u201d"      # cp1252-safe stays


def test_full_length_summaries_are_not_truncated():
    for n in (100, 250, 500):
        last = A.summaries[n].split(". ")[-1].rstrip(".")
        assert last[-25:] in " ".join(_text(build_paper_report(A, n)).split())
