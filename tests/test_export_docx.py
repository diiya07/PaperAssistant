"""Word export: opens, contains the content, and survives hostile text."""
import sys, pathlib, io, shutil, subprocess, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from dataclasses import replace
from docx import Document
from core.citations import with_overrides
from core.compare import compare_papers
from core.export_docx import CELL_LIMIT, build_comparison_docx, build_paper_docx, clean
from core.pipeline import analyze_document
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.sample_papers import PAPER_C


def _a(text, name="p.txt"):
    return analyze_document(validate_upload(name, text.encode()))


A, C = _a(SAMPLE), _a(PAPER_C, "c.txt")


def _text(data: bytes) -> str:
    assert data[:2] == b"PK"
    d = Document(io.BytesIO(data))
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        parts += [c.text for r in t.rows for c in r.cells]
    return "\n".join(parts)


def test_paper_report_contents():
    t = _text(build_paper_docx(A, 250))
    for needle in ("Deep Learning for Early Plant Disease", "Summary (about 250 words)", "Contributions stated",
                   "PlantVillage", "Structure checklist", "Research gaps", "Limitations", "ResNet-50", "Related work",
                   "Citation (APA"):
        assert needle in t, needle


def test_chosen_citation_style_and_corrections_are_used():
    fixed = with_overrides(A.key_info, "Right Title", "Ada Lovelace", "2021")
    t = _text(build_paper_docx(A, 100, fixed, "IEEE"))
    assert "Citation (IEEE" in t and 'A. Lovelace, "Right Title," 2021.' in t
    assert "TY  - GEN" in _text(build_paper_docx(A, 100, fixed, "RIS"))
    assert "Citation (APA" in _text(build_paper_docx(A, 100, fixed, "unknown"))


def test_hostile_text_is_kept_as_plain_text_and_invalid_characters_do_not_crash():
    evil = '<img src="file:///etc/passwd"/> =cmd|calc \x00\x07\ud800 \ufffe \u0001 </w:t><w:p>'
    a = replace(A, name="evil.txt", key_info=replace(A.key_info, title=evil, problem=evil, findings=[evil],
                                                      datasets=[evil], authors=[evil]),
                summaries={100: evil}, contributions=[replace(A.contributions[0], text=evil)])
    data = build_paper_docx(a, 100)
    t = _text(data)
    assert '<img src="file:///etc/passwd"/>' in t and "root:x:" not in t and "\x00" not in t
    assert "word/media" not in " ".join(__import__("zipfile").ZipFile(io.BytesIO(data)).namelist())


def test_clean_helper():
    assert clean("a\x00b\x07c") == "abc" and clean("x" * 20, 10).endswith("\u2026") and len(clean("x" * 20, 10)) == 10
    assert clean(None) == "" and clean("a\ufffeb\uffff") == "ab"


def test_huge_values_are_bounded():
    a = replace(A, key_info=replace(A.key_info, datasets=["X" * 50000], findings=["Y" * 50000]))
    data = build_paper_docx(a, 100)
    d = Document(io.BytesIO(data))
    assert all(len(c.text) <= CELL_LIMIT for t in d.tables for r in t.rows for c in r.cells)
    assert len(data) < 2_000_000


def test_empty_summary_and_missing_parts():
    a = replace(A, summaries={}, contributions=[], quality=[], section_summaries={}, has_sections=False)
    t = _text(build_paper_docx(a, 250))
    assert "Not enough readable text" in t and "Structure checklist" not in t


def test_comparison_report():
    c = compare_papers([A, C])
    t = _text(build_comparison_docx(c))
    for needle in ("Paper comparison", "P1", "P2", "Similarity", "Side-by-side overview", "Most similar"):
        assert needle in t
    evil = "<img src=x> \x00"
    t2 = _text(build_comparison_docx(replace(c, names=[evil, evil])))
    assert "<img src=x>" in t2 and "\x00" not in t2


def test_opens_in_a_real_word_processor_when_libreoffice_is_installed():
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return
    with tempfile.TemporaryDirectory() as d:
        for name, data in (("r.docx", build_paper_docx(A, 250)), ("c.docx", build_comparison_docx(compare_papers([A, C])))):
            pathlib.Path(d, name).write_bytes(data)
            subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", d, str(pathlib.Path(d, name))],
                           capture_output=True, timeout=120, check=False)
            pdf = pathlib.Path(d, name.replace(".docx", ".pdf"))
            assert pdf.exists() and pdf.read_bytes().startswith(b"%PDF"), name
