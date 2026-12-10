"""PDF and Markdown exports: citation style, contributions, extra sections, checklist, backward compatibility."""
import sys, pathlib, io
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from dataclasses import replace
from pypdf import PdfReader
from core.citations import with_overrides
from core.export import build_paper_markdown, build_paper_report
from core.pipeline import PaperAnalysis, analyze_document
from core.validators import validate_upload
from tests.sample_paper import SAMPLE

A = analyze_document(validate_upload("p.txt", SAMPLE.encode()))


def _pdf(b):
    return " ".join(" ".join((p.extract_text() or "").split()) for p in PdfReader(io.BytesIO(b)).pages)


def test_markdown_default_keeps_apa_and_bibtex():
    md = build_paper_markdown(A, 250)
    assert "Sharma, A., Verma, R., & Nair, P. (2023)." in md and "@article{sharma2023deep" in md


def test_markdown_uses_the_chosen_style_only():
    fixed = with_overrides(A.key_info, "Right Title", "Ada Lovelace", "2021")
    md = build_paper_markdown(A, 250, fixed, "MLA")
    assert 'Lovelace, Ada. "Right Title." 2021.' in md and "@article" not in md and "Citation (MLA" in md
    assert "```bibtex" in build_paper_markdown(A, 250, fixed, "BibTeX")
    assert "TY  - GEN" in build_paper_markdown(A, 250, fixed, "RIS")


def test_new_sections_appear_in_markdown_and_pdf():
    md = build_paper_markdown(A, 250)
    for needle in ("## Contributions stated by the authors", "### Abstract", "### Related work", "### Limitations",
                   "## Structure checklist"):
        assert needle in md, needle
    t = _pdf(build_paper_report(A, 250, None, "Harvard"))
    for needle in ("Contributions stated", "Related work", "Structure checklist", "Citation (Harvard", "(2023)"):
        assert needle in t, needle


def test_markdown_hostile_contribution_and_checklist_text():
    evil = "![x](http://evil/p.png) <b>x</b>"
    a = replace(A, contributions=[replace(A.contributions[0], text=evil)])
    md = build_paper_markdown(a, 250)
    assert "![x]" not in md and "<b>" not in md


def test_old_style_analysis_without_new_fields_still_exports():
    old = PaperAnalysis(name="o.txt", sha256="x", pages=None, truncated=False, word_count=10, sections_found=[],
                        has_sections=False, summaries={100: "One sentence."}, section_summaries={},
                        key_info=A.key_info, gaps=A.gaps, insights=A.insights, body_text="b", text="t")
    assert old.contributions == [] and old.quality == [] and old.sentences == []
    assert "One sentence." in build_paper_markdown(old, 100)
    assert build_paper_report(old, 100).startswith(b"%PDF")
