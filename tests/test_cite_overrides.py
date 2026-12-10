"""User corrections to auto-detected title/authors/year feed the citations."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from datetime import date

from core.citations import MAX_AUTHORS, apa, bibtex, parse_authors, parse_year, with_overrides
from core.export import build_paper_markdown
from core.key_info import KeyInfo
from core.pipeline import analyze_document
from core.validators import validate_upload

KI = KeyInfo(title="Wrong Title", authors=["Wrong Person"], year=1999)


def test_none_keeps_detected_values():
    out = with_overrides(KI)
    assert (out.title, out.authors, out.year) == ("Wrong Title", ["Wrong Person"], 1999)


def test_corrections_replace_detected_values_without_mutating_the_original():
    out = with_overrides(KI, "Right Title", "Ada Lovelace; Alan Turing", "2021")
    assert (out.title, out.authors, out.year) == ("Right Title", ["Ada Lovelace", "Alan Turing"], 2021)
    assert KI.title == "Wrong Title" and KI.year == 1999
    assert apa(out, "f.pdf").startswith("Lovelace, A., & Turing, A. (2021). Right Title.")
    assert "year = {2021}" in bibtex(out, "f.pdf")


def test_author_parsing_forms():
    assert parse_authors("Ada Lovelace, Alan Turing") == ["Ada Lovelace", "Alan Turing"]
    assert parse_authors("Ada Lovelace and Alan Turing") == ["Ada Lovelace", "Alan Turing"]
    assert parse_authors("Lovelace, Ada; Turing, Alan") == ["Lovelace, Ada", "Turing, Alan"]
    assert parse_authors("   ") == []
    assert len(parse_authors(", ".join(f"Person {i}" for i in range(100)))) == MAX_AUTHORS


def test_year_parsing_rejects_nonsense():
    assert parse_year("2020") == 2020 and parse_year(" 2020 ") == 2020
    for bad in ("", "20", "abcd", "1800", str(date.today().year + 5), "2020; DROP", "20.20"):
        assert parse_year(bad) is None


def test_clearing_a_field_falls_back_safely():
    out = with_overrides(KI, "", "", "")
    assert out.title is None and out.authors == [] and out.year is None
    assert apa(out, "paper.pdf") == "Unknown author (n.d.). paper.pdf."


def test_hostile_text_cannot_break_out_of_citation_blocks():
    out = with_overrides(KI, "T```\n# injected", "A`B", "2020")
    assert "```" not in apa(out, "f") and "```" not in bibtex(out, "f")


def test_markdown_report_uses_corrected_citation():
    text = "Abstract\n" + "We study plant disease detection with deep learning on leaf images. " * 12
    a = analyze_document(validate_upload("p.txt", text.encode()))
    fixed = with_overrides(a.key_info, "Right Title", "Ada Lovelace", "2021")
    md = build_paper_markdown(a, 100, fixed)
    assert "## Summary (about 100 words)" in md and "Citation" not in md
    assert "Lovelace" not in build_paper_markdown(a, 100)
