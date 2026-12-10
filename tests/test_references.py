"""Reference list parsing and statistics."""
import sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from datetime import date
from core.pipeline import analyze_document
from core.references import (MAX_ENTRIES, analyze_references, entry_authors, entry_year, split_entries)
from core.validators import validate_upload
from tests.sample_paper import SAMPLE

IEEE = """References
[1] K. He, X. Zhang, S. Ren and J. Sun, "Deep residual learning for image recognition," in CVPR, 2016.
[2] D. Hughes and M. Salathe, "An open access repository of images on plant health," arXiv:1511.08060, 2015.
[3] K. He, G. Gkioxari, P. Dollar and R. Girshick, "Mask R-CNN," in ICCV, 2017.
[4] S. Ren, K. He, R. Girshick and J. Sun, "Faster R-CNN," IEEE TPAMI, vol. 39, 2017.
"""
APA = """References
Sharma, A., Verma, R., & Nair, P. (2023). Deep learning for plant disease detection. Journal of Agri AI, 4(2), 10-20.
He, K., Zhang, X., Ren, S., & Sun, J. (2016). Deep residual learning for image recognition. CVPR.
Sharma, A., & Kumar, V. (2021). Leaf images at scale.
Hughes, D., & Salathe, M. (2015). An open access repository. arXiv:1511.08060.
Verma, R., Sharma, A., et al. (2019). Crop loss survey. Agriculture Today.
"""
VANCOUVER = """1. Sharma A, Verma R, Nair P. Plant disease detection. J Agri AI. 2023;4:10-20.
2. He K, Zhang X, Ren S, Sun J. Deep residual learning. CVPR. 2016.
3. Sharma A, Kumar V. Leaf images at scale. Nat Agri. 2021;3:1-9.
"""


def test_numbered_ieee_list():
    r = analyze_references(IEEE)
    assert r.count == 4 and r.years == {2015: 1, 2016: 1, 2017: 2} and r.with_year == 4
    assert ("He, K.", 3) in r.top_authors and ("Girshick, R.", 2) in r.top_authors
    assert (r.oldest, r.newest, r.median_year) == (2015, 2017, 2017)


def test_author_year_apa_list_with_wrapped_author_lines():
    wrapped = APA.replace("Sharma, A., Verma, R., & Nair, P. (2023)", "Sharma, A., Verma, R.,\nNair, P. (2023)")
    for text in (APA, wrapped):
        r = analyze_references(text)
        assert r.count == 5 and r.years[2023] == 1 and dict(r.top_authors)["Sharma, A."] == 3


def test_vancouver_and_blank_line_separated_lists():
    r = analyze_references(VANCOUVER)
    assert r.count == 3 and r.years == {2016: 1, 2021: 1, 2023: 1} and dict(r.top_authors) == {"Sharma, A.": 2}
    blocks = "\n\n".join(l for l in APA.split("\n")[1:])
    assert analyze_references(blocks).count == 5


def test_year_rules_ignore_arxiv_ids_and_page_numbers():
    assert entry_year("A. Author, \"Title,\" arXiv:2005.14165, 2020.") == 2020
    assert entry_year("Author, A. (2019). Title. J, 12(3), 1999-2005.") == 2019
    assert entry_year("No year at all in this entry text here.") is None
    assert entry_year(f"Author, A. ({date.today().year + 5}). Future paper.") is None
    assert entry_year("Old, B. (1850). Too old to count.") is None


def test_authors_are_counted_once_per_reference_and_capped():
    assert entry_authors("Sharma, A., Sharma, A., & Nair, P. (2023). Title.") == ["Sharma, A.", "Nair, P."]
    many = "A. Aa, " + ", ".join(f"B. Name{i}x" for i in range(60)) + ', "Title," 2020.'
    assert len(entry_authors(many)) <= 20


def test_two_numbered_entries_are_accepted_but_other_pairs_are_not():
    two = '[1] A. Author, "A long enough title about leaves," J. Bot., 2020.\n[2] B. Writer, "Another long title about trees," 2021.'
    assert analyze_references(two).count == 2
    assert analyze_references(two.replace("[2]", "[7]")) is None or analyze_references(two.replace("[2]", "[7]")).count != 2


def test_nothing_found_returns_none_and_short_input_is_safe():
    for text in ("", "   ", "References", "Hello.", "[1] x\n[2] y"):
        assert analyze_references(text) is None


def test_no_repeated_author_gives_empty_top_list():
    r = analyze_references(VANCOUVER.replace("Sharma A, Verma", "Okafor A, Verma").replace("Sharma A, Kumar", "Lopez A, Kumar"))
    assert r.count == 3 and r.top_authors == []


def test_recent_share_and_missing_years():
    y = date.today().year
    r = analyze_references(f"1. Smith J. Recent work on plants. J Bot. {y}\n2. Brown K. Older work on plants. J Bot. 2001\n3. Lee M. Undated work on plants. J Bot. n.d.")
    assert r.count == 3 and r.with_year == 2 and r.recent_share == 0.5
    none = analyze_references("1. Smith J. Work on plants. J Bot. n.d.\n2. Brown K. Work on trees. J Bot. n.d.\n3. Lee M. Work on grass. J Bot. n.d.")
    assert none.with_year == 0 and none.recent_share is None and none.newest is None


def test_hostile_and_huge_input_is_bounded_and_fast():
    t = time.time()
    big = "\n".join(f"[{i}] A. Name{i}, \"Title number {i} about plants,\" J. Bot., {1990 + i % 30}." for i in range(5000))
    r = analyze_references(big)
    assert 900 <= r.count <= MAX_ENTRIES
    for text in ("[1] " * 100000, "x" * 400000, "Smith, J. 2020 " * 50000, "\n".join(["(1) " + "a" * 700] * 3000), "\x00" * 5000):
        analyze_references(text)
    assert time.time() - t < 10
    evil = analyze_references('1. <img src=x onerror=alert(1)> A. Evil, "Title," 2020.\n2. <b>x</b> A. Evil, "T2," 2021.\n3. A. Evil, "T3," 2022.')
    assert evil is not None and all(len(n) < 40 for n, _ in evil.top_authors)


def test_pipeline_attaches_stats_for_the_sample_paper_and_none_without_a_list():
    a = analyze_document(validate_upload("p.txt", SAMPLE.encode()))
    assert a.references is not None and a.references.count == 2 and a.references.years == {2015: 1, 2016: 1}
    b = analyze_document(validate_upload("b.txt", ("Plain essay about leaves and light. " * 30).encode()))
    assert b.references is None
