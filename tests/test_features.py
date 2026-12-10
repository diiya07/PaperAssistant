import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import csv, io, re, time
from dataclasses import replace
import pytest
from core.cite import apa, bibtex
from core.compare import compare_papers
from core.export import build_comparison_csv, build_paper_markdown, csv_safe
from core.insights import abbreviations, keywords, reading_ease
from core.key_info import KeyInfo
from core.pipeline import analyze_document
from core.search import MAX_RESULTS, search_paper
from core.security import md_highlight, md_safe
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.sample_papers import PAPER_B, PAPER_C


def _a(text, name="p.txt"):
    return analyze_document(validate_upload(name, text.encode()))


A, B, C = _a(SAMPLE), _a(PAPER_B), _a(PAPER_C)


# ---------------------------------------------------------------- insights
def test_insights_basics():
    i = A.insights
    assert i.reading_minutes >= 1 and 0 < i.reading_ease < 100 and i.reading_label
    assert 20 <= len(i.tldr.split()) <= 70
    assert i.keywords and all(c >= 2 for _, c in i.keywords)
    assert {"methodology", "results"} <= set(i.section_words)
    assert ("CNN", "convolutional neural network") in i.abbreviations


def test_abbreviations_require_matching_initials():
    text = "We used a Support Vector Machine (SVM) and the World Health Organization (WHO). Random words here (ABC)."
    got = dict(abbreviations(text))
    assert got.get("SVM") == "Support Vector Machine" and got.get("WHO") == "World Health Organization"
    assert "ABC" not in got                                     # initials do not match


def test_readability_orders_simple_below_complex():
    easy = ["The cat sat on the mat."] * 20
    hard = ["Notwithstanding methodological heterogeneity, multidimensional regularisation substantially "
            "attenuates generalisation discrepancies."] * 20
    assert reading_ease(easy) > reading_ease(hard)
    assert reading_ease(["too short"]) == 0.0


def test_keywords_skip_generic_words():
    kws = dict(keywords(["The proposed method uses neural networks. Neural networks learn features."] * 3))
    assert "proposed" not in kws and "method" not in kws and any("neural" in k for k in kws)


# ---------------------------------------------------------------- citation
def test_citation_formats():
    assert apa(A.key_info, A.name).startswith("Sharma, A., Verma, R., & Nair, P. (2023).")
    b = bibtex(A.key_info, A.name)
    assert b.startswith("@article{sharma2023deep,") and "Sharma, Anita and Verma, Rahul" in b


def test_bibtex_cannot_be_broken_out_of():
    evil = KeyInfo(title="} @evil{x, title = {pwned \\input{/etc/passwd} 100% $x$ `", authors=["A} B{ C"], year=2020)
    b = bibtex(evil, "f.txt")
    unescaped_open = len(re.findall(r"(?<!\\)\{", b)); unescaped_close = len(re.findall(r"(?<!\\)\}", b))
    assert unescaped_open == unescaped_close                    # braces stay balanced: no breakout
    assert b.count("@article") == 1 and "`" not in b and "\n}" in b


# ---------------------------------------------------------------- search
def test_search_finds_and_highlights():
    hits = search_paper(A.text, "accuracy ResNet-50")
    assert hits and all(any(m for _, m in h.parts) for h in hits)
    assert any(h.section == "Results" for h in hits)
    flat = "".join(t for t, _ in hits[0].parts)
    assert "accuracy" in flat.lower() and "resnet" in flat.lower()


def test_search_limits_and_edge_cases():
    assert search_paper(A.text, "") == [] and search_paper(A.text, "   ") == []
    assert search_paper(A.text, "zzzzqqqq") == []
    many = "\n".join(f"Sentence number {i} mentions plant disease in some detail here today." for i in range(200))
    assert len(search_paper(many, "plant disease")) <= MAX_RESULTS
    t = time.time(); search_paper(SAMPLE * 50, "a" * 500 + " " + "b " * 50); assert time.time() - t < 3


def test_highlight_markdown_is_safe():
    parts = [("![x](http://evil/p.png) ", False), ("plant", True), (" $$x$$ :red[hi] <b>", False)]
    md = md_highlight(parts)
    assert "**plant**" in md
    assert not re.search(r"(?<!\\)[\[\]()<>$:]", md.replace("**plant**", ""))


# ---------------------------------------------------------------- exports
def test_markdown_export_has_no_live_markup():
    evil = '![x](http://evil/p.png) <script>alert(1)</script> [click](javascript:1)'
    a = replace(A, key_info=replace(A.key_info, title=evil, findings=[evil], datasets=[evil], problem=evil))
    md = build_paper_markdown(a, 250)
    assert md.startswith("# ") and "## Citation" in md and "## Insights" in md
    body = md.split("## Citation")[0]               # the citation block is code-fenced and backtick-free
    assert not re.search(r"(?<!\\)[\[\]<>]", body.replace("\n- ", "\n")), "unescaped [ ] < > found"
    assert "\\[click\\]" in body and "\\<script\\>" in body and "\\!\\[x\\]" in body


def test_csv_blocks_formula_injection():
    for v in ("=cmd|' /C calc'!A0", "+1+1", "-2+3", "@SUM(1+1)", " =HYPERLINK(\"http://x\")"):
        assert csv_safe(v).startswith("'"), v
    assert csv_safe("normal text") == "normal text"
    evil = "=HYPERLINK(\"http://evil\",\"x\")"
    c = compare_papers([A, C])
    c.overview[0]["P1"] = evil; c.names[0] = "+evil.txt"
    text = build_comparison_csv(c)
    assert text.startswith("\ufeff")
    cells = [cell for row in csv.reader(io.StringIO(text.lstrip("\ufeff"))) for cell in row]
    assert not any(cell[:1] in "=+@" for cell in cells if cell)
    assert "Similarity" in text and "Reported metric values" in text


def test_secret_redaction_covers_new_key_format():
    import logging
    from core.security import RedactingFilter
    fake = "AQ." + "x" * 40
    rec = logging.LogRecord("x", logging.INFO, "", 0, f"using {fake} now", (), None)
    RedactingFilter().filter(rec)
    assert fake not in rec.msg
