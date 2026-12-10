"""Seven citation styles, name handling, and hostile text."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import core.cite as old_api
from core import citations
from core.citations import (STYLES, apa, bibtex, chicago, citation_file, format_citation, harvard, ieee, mla,
                            normalize_style, ris, with_overrides)
from core.key_info import KeyInfo

KI = KeyInfo(title="Deep Learning for Early Plant Disease Detection",
             authors=["Anita Sharma", "Rahul Verma", "Priya Nair"], year=2023)


def test_every_style_for_a_three_author_paper():
    f = lambda s: format_citation(KI, "f.pdf", s)
    assert f("APA") == "Sharma, A., Verma, R., & Nair, P. (2023). Deep Learning for Early Plant Disease Detection."
    assert f("MLA") == 'Sharma, Anita, et al. "Deep Learning for Early Plant Disease Detection." 2023.'
    assert f("IEEE") == 'A. Sharma, R. Verma, and P. Nair, "Deep Learning for Early Plant Disease Detection," 2023.'
    assert f("Harvard") == "Sharma, A., Verma, R. and Nair, P. (2023) 'Deep Learning for Early Plant Disease Detection'."
    assert f("Chicago") == 'Sharma, Anita, Rahul Verma, and Priya Nair. 2023. "Deep Learning for Early Plant Disease Detection."'
    assert f("BibTeX").startswith("@article{sharma2023deep,") and "Sharma, Anita and Verma, Rahul" in f("BibTeX")
    r = f("RIS").split("\n")
    assert r[0] == "TY  - GEN" and "AU  - Sharma, Anita" in r and "PY  - 2023" in r and r[-1].startswith("ER  -")


def test_style_list_matches_formatters_and_old_api_still_works():
    assert STYLES == ("APA", "MLA", "IEEE", "Harvard", "Chicago", "BibTeX", "RIS")
    for s in STYLES:
        assert format_citation(KI, "f.pdf", s)
    assert old_api.apa is citations.apa and old_api.bibtex is citations.bibtex
    assert old_api.with_overrides is citations.with_overrides and old_api.MAX_AUTHORS == citations.MAX_AUTHORS


def test_apa_and_bibtex_unchanged_for_ordinary_names():
    assert apa(KI, "f.pdf") == format_citation(KI, "f.pdf", "APA")
    assert bibtex(KI, "f.pdf") == format_citation(KI, "f.pdf", "BibTeX")
    assert apa(KeyInfo(), "paper.pdf") == "Unknown author (n.d.). paper.pdf."


def test_one_two_and_many_authors():
    one = KeyInfo(title="T", authors=["Ada Lovelace"], year=2020)
    two = KeyInfo(title="T", authors=["Ada Lovelace", "Alan Turing"], year=2020)
    many = KeyInfo(title="T", authors=[f"First{i} Last{i}" for i in range(12)], year=2020)
    assert mla(one, "f") == 'Lovelace, Ada. "T." 2020.' and mla(two, "f") == 'Lovelace, Ada, and Alan Turing. "T." 2020.'
    assert ieee(two, "f") == 'A. Lovelace and A. Turing, "T," 2020.'
    assert harvard(two, "f") == "Lovelace, A. and Turing, A. (2020) 'T'."
    assert chicago(two, "f") == 'Lovelace, Ada, and Alan Turing. 2020. "T."'
    assert ieee(many, "f").startswith("F. Last0 et al.,") and harvard(many, "f").startswith("Last0, F. et al. (2020)")
    assert "et al." in chicago(many, "f") and mla(many, "f").startswith("Last0, First0, et al.")


def test_last_comma_first_and_name_particles():
    ki = KeyInfo(title="T", authors=["Lovelace, Ada", "Ludwig van Beethoven", "Do Nguyen"], year=2020)
    assert apa(ki, "f").startswith("Lovelace, A., van Beethoven, L., & Nguyen, D. (2020).")
    assert "Lovelace, Ada" in ris(ki, "f") and "AU  - van Beethoven, Ludwig" in ris(ki, "f")


def test_missing_year_authors_and_title_fall_back_cleanly():
    empty = KeyInfo()
    assert mla(empty, "my paper.pdf") == '"my paper.pdf." n.d.'
    assert ieee(empty, "p.pdf") == '"p.pdf," n.d.'
    assert harvard(empty, "p.pdf").startswith("Unknown author (n.d.)")
    assert "PY" not in ris(empty, "p.pdf") and "year" not in bibtex(empty, "p.pdf")
    assert apa(KeyInfo(title="Why?", year=2020), "f").endswith("(2020). Why?")


def test_style_normalising_and_download_types():
    assert normalize_style(None) == "APA" and normalize_style("Vancouver") == "APA" and normalize_style("MLA") == "MLA"
    assert format_citation(KI, "f", "nonsense") == apa(KI, "f")
    assert citation_file("BibTeX")[0] == "bib" and citation_file("RIS")[0] == "ris" and citation_file("APA")[0] == "txt"


def test_overrides_feed_every_style():
    fixed = with_overrides(KI, "Right Title", "Ada Lovelace", "2021")
    for s in STYLES:
        out = format_citation(fixed, "f", s)
        assert "Right Title" in out and "Lovelace" in out and "Sharma" not in out and "2021" in out


def test_hostile_text_cannot_inject_fields_or_break_blocks():
    evil = KeyInfo(title="T```\nER  - \nTY  - JOUR\x00\x07", authors=["A`B\nAU  - Fake, Person", "x" * 500], year=2020)
    r = ris(evil, "f").split("\n")
    assert r.count("ER  - ") == 1 and r.count("TY  - GEN") == 1 and not any(l.startswith("TY  - JOUR") for l in r)
    for s in STYLES:
        out = format_citation(evil, "f", s)
        assert "```" not in out and "\x00" not in out
        if s != "RIS":
            assert "\n" not in out or s == "BibTeX"
    b = format_citation(KeyInfo(title="50% {a} & #b_c", authors=["X Y"], year=2020), "f", "BibTeX")
    assert r"50\% \{a\} \& \#b\_c" in b


def test_huge_author_list_is_capped():
    ki = KeyInfo(title="T", authors=[f"Person{i} Name{i}" for i in range(5000)], year=2020)
    for s in STYLES:
        assert len(format_citation(ki, "f", s)) < 6000
