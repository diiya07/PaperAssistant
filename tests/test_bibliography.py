"""Bibliography of several papers, and the optional publication details in every citation style."""
import sys, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.bibliography import MAX_ITEMS, BibItem, build_bibliography
from core.citations import STYLES, citation_file, clean_extra, format_citation
from core.key_info import KeyInfo
from tests.ui_stub import FakeUpload, installed, run_app
from tests.sample_paper import SAMPLE
from tests.sample_papers import PAPER_B

KI = KeyInfo(title="Deep Learning for Plant Disease Detection", authors=["Anita Sharma", "Rahul Verma"], year=2023)
FULL = {"journal": "Journal of Agri AI", "volume": "4", "issue": "2", "pages": "10\u201320", "doi": "10.1234/abc.5"}


def _items():
    return [BibItem(KeyInfo(title="Zebra stripes", authors=["Zed Zimmer"], year=2020), "z.pdf"),
            BibItem(KeyInfo(title="Alpha methods", authors=["Ann Adams"], year=2021), "a.pdf"),
            BibItem(KeyInfo(title="Alpha methods II", authors=["Ann Adams"], year=2019), "a2.pdf"),
            BibItem(KeyInfo(title="No authors here", authors=[], year=2022), "n.pdf")]


# ------------------------------------------------------------------ extra details in every style
def test_clean_extra_keeps_only_valid_details():
    assert clean_extra(FULL) == {"journal": "Journal of Agri AI", "volume": "4", "issue": "2", "pages": "10-20", "doi": "10.1234/abc.5"}
    assert clean_extra(None) == {} and clean_extra({}) == {} and clean_extra({"junk": "x", "authors": "evil"}) == {}
    bad = {"journal": "J`\n<b>x</b>" + "y" * 500, "volume": "<script>", "issue": "1;2", "pages": "../../etc", "doi": "10.1/x y"}
    got = clean_extra(bad)
    assert "volume" not in got and "issue" not in got and "pages" not in got and "doi" not in got
    assert "`" not in got["journal"] and "\n" not in got["journal"] and len(got["journal"]) <= 200
    for doi in ("10.1234/ok-1", "10.12345678/a.b_c(d)", "10.1234/" + "a" * 200):
        assert clean_extra({"doi": doi}).get("doi") == doi
    for doi in ("doi:10.1234/x", "https://doi.org/10.1234/x", "10.12/x", "10.1234/", "10.1234/a{b}", "10.1234/a%b", "10.1234/<b>"):
        assert "doi" not in clean_extra({"doi": doi}), doi
    assert clean_extra({"pages": "e1234"}).get("pages") == "e1234" and clean_extra({"pages": "100 - 110"}).get("pages") == "100-110"


def test_every_style_shows_the_details_and_is_unchanged_without_them():
    for style in STYLES:
        plain = format_citation(KI, "f.pdf", style)
        assert format_citation(KI, "f.pdf", style, None) == plain == format_citation(KI, "f.pdf", style, {}) == format_citation(KI, "f.pdf", style, {"junk": "x"})
        full = format_citation(KI, "f.pdf", style, FULL)
        assert "Journal of Agri AI" in full and "10.1234/abc.5" in full and "20" in full, style
    f = lambda s: format_citation(KI, "f.pdf", s, FULL)
    assert f("APA").endswith("Journal of Agri AI, 4(2), 10-20. https://doi.org/10.1234/abc.5")
    assert 'vol. 4, no. 2, 2023, pp. 10-20, https://doi.org/10.1234/abc.5.' in f("MLA")
    assert 'vol. 4, no. 2, pp. 10-20, 2023, doi: 10.1234/abc.5.' in f("IEEE")
    assert "'Deep Learning for Plant Disease Detection', Journal of Agri AI, 4(2), pp. 10-20. doi:10.1234/abc.5" in f("Harvard")
    assert 'Journal of Agri AI 4 (2): 10-20. https://doi.org/10.1234/abc.5' in f("Chicago")
    b = f("BibTeX")
    assert "journal = {Journal of Agri AI}" in b and "pages = {10--20}" in b and "doi = {10.1234/abc.5}" in b and "outside lookup" in b
    r = f("RIS").split("\n")
    assert r[0] == "TY  - JOUR" and "SP  - 10" in r and "EP  - 20" in r and "DO  - 10.1234/abc.5" in r and r[-1].startswith("ER  -")


def test_partial_details_and_hostile_details_cannot_inject_fields():
    only_doi = {"doi": "10.1234/abc"}
    assert format_citation(KI, "f", "APA", only_doi).endswith("Detection. https://doi.org/10.1234/abc")
    assert "TY  - GEN" in format_citation(KI, "f", "RIS", only_doi)
    evil = {"journal": "J\nER  - \nTY  - JOUR\nDO  - 10.9/evil", "volume": "1\nVL  - 9", "doi": "10.1234/x\nDO  - 10.9/evil"}
    r = format_citation(KI, "f", "RIS", evil).split("\n")
    assert r.count("ER  - ") == 1 and sum(l.startswith("DO  -") for l in r) == 0 and sum(l.startswith("TY  -") for l in r) == 1
    b = format_citation(KI, "f", "BibTeX", {"journal": "A & B {C} 100% #1_x"})
    assert r"A \& B \{C\} 100\% \#1\_x" in b


# ------------------------------------------------------------------ bibliography
def test_alphabetical_styles_sort_by_first_author_then_year():
    for style in ("APA", "MLA", "Harvard", "Chicago"):
        entries = build_bibliography(_items(), style).strip().split("\n\n")
        assert len(entries) == 4
        order = [next(n for n in ("Adams", "Zimmer", "No authors") if n in e) for e in entries]
        assert order == ["Adams", "Adams", "No authors", "Zimmer"], (style, order)
        assert "2019" in entries[0] and "2021" in entries[1]                      # same author: older first
        assert build_bibliography(_items(), style).endswith("\n")


def test_ieee_is_numbered_in_the_given_order():
    entries = build_bibliography(_items(), "IEEE").strip().split("\n\n")
    assert [e[:4] for e in entries] == ["[1] ", "[2] ", "[3] ", "[4] "] and "Z. Zimmer" in entries[0] and "A. Adams" in entries[1]


def test_bibtex_keys_are_unique_and_a_comment_header_explains_the_content():
    items = [BibItem(KI, "a.pdf"), BibItem(KI, "b.pdf"), BibItem(KI, "c.pdf")]
    out = build_bibliography(items, "BibTeX")
    keys = re.findall(r"@article\{([^,]+),", out)
    assert keys == ["sharma2023deep", "sharma2023deepb", "sharma2023deepc"] and len(set(keys)) == 3
    assert out.startswith("% Paper Assistant bibliography (3 entries)") and out.count("@article{") == 3
    assert not re.search(r"^% .*@article", out, re.M)


def test_ris_records_are_separate_and_complete():
    out = build_bibliography(_items(), "RIS")
    recs = out.strip().split("\n\n")
    assert len(recs) == 4 and all(r.startswith("TY  - ") and r.rstrip().endswith("ER  -") for r in recs)


def test_extras_and_corrections_reach_each_entry():
    out = build_bibliography([BibItem(KI, "a.pdf", FULL), BibItem(KeyInfo(title="Other", authors=["Bo Chen"], year=2020), "b.pdf")], "APA")
    assert "Journal of Agri AI" in out and out.count("https://doi.org/") == 1


def test_empty_unknown_style_and_size_cap():
    assert build_bibliography([], "APA") == ""
    assert build_bibliography(_items(), "Vancouver") == build_bibliography(_items(), "APA")
    many = [BibItem(KeyInfo(title=f"T{i}", authors=[f"A{i} B{i}"], year=2000 + i % 20), f"{i}.pdf") for i in range(500)]
    assert build_bibliography(many, "BibTeX").count("@article{") == MAX_ITEMS


def test_hostile_titles_authors_and_names_cannot_break_the_file_format():
    evil = KeyInfo(title="T```\nER  - \nTY  - JOUR\x00", authors=["A`B\nAU  - Fake, Person"], year=2020)
    for style in STYLES:
        out = build_bibliography([BibItem(evil, "x\ny.pdf"), BibItem(evil, "z.pdf")], style)
        assert "```" not in out and "\x00" not in out
    ris = build_bibliography([BibItem(evil, "x.pdf")] * 2, "RIS")
    assert ris.count("ER  - ") == 2 and ris.count("TY  - GEN") == 2 and "TY  - JOUR" not in ris


# ------------------------------------------------------------------ UI
def _two_papers(setup=lambda st: None):
    with installed() as st:
        st.uploads = [FakeUpload("a.txt", SAMPLE.encode()), FakeUpload("b.txt", PAPER_B.encode())]
        setup(st)
        assert run_app(ROOT, st) is None
        return st


def _bib(st):
    return [(a[0], k) for a, k in st.called("download_button") if a[0].startswith("Download bibliography")]


def test_ui_bibliography_download_appears_only_with_two_or_more_papers():
    st = _two_papers()
    (label, k), = _bib(st)
    assert label == "Download bibliography (all 2 papers)" and k["file_name"] == "bibliography.txt"
    assert k["data"].count("(") >= 2 and "Sharma" in k["data"]
    with installed() as st1:
        st1.uploads = [FakeUpload("a.txt", SAMPLE.encode())]
        run_app(ROOT, st1)
        assert not _bib(st1)


def test_ui_bibliography_follows_style_corrections_and_details():
    def setup(st):
        st.session_state.cite_style = "BibTeX"
    st = _two_papers(setup)
    (_, k), = _bib(st)
    assert k["file_name"] == "bibliography.bib" and k["data"].count("@article{") == 2 and k["data"].startswith("% Paper Assistant")
    from core.validators import validate_upload
    sha = validate_upload("a.txt", SAMPLE.encode()).sha256

    def setup2(st):
        st.session_state.cite_style = "APA"
        st.session_state[f"cite_title_{sha}"] = "My Corrected Title"
        st.session_state[f"cite_extra_{sha}"] = {"journal": "Corrected Journal", "doi": "10.1234/fixed"}
    st = _two_papers(setup2)
    (_, k), = _bib(st)
    assert "My Corrected Title" in k["data"] and "Corrected Journal" in k["data"] and "https://doi.org/10.1234/fixed" in k["data"]
    md = [k2["data"] for a, k2 in st.called("download_button") if a[0] == "Report (Markdown)"][0]
    assert "Corrected Journal" in md                                                        # reports use the details too
