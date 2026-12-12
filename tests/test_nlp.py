import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import re
from core.gaps import find_gaps
from core.key_info import extract_key_info
from core.preprocess import clean_text, split_sentences
from core.sections import detect_sections, summarize_sections
from core.security import escape_markdown
from core.summarizer import Sentence, rank_sentences, select
from tests.sample_paper import SAMPLE


def test_clean_text_rejoins_hyphenation_and_drops_page_numbers():
    out = clean_text("This is a classi-\nfication task.\n12\nNext line.")
    assert "classification" in out and "\n12\n" not in out


def test_sentence_splitter_protects_abbreviations_and_decimals():
    s = split_sentences("Smith et al. reported 96.4% accuracy. We used Fig. 3 and e.g. ResNet. J. Doe agreed.")
    assert len(s) == 3 and "96.4%" in s[0]


def test_section_detection():
    secs = detect_sections(clean_text(SAMPLE))
    assert secs.has_structure
    for c in ("abstract", "introduction", "methodology", "results", "conclusion", "limitations"):
        assert c in secs.found
    assert "PlantVillage" in secs.get("methodology")
    assert "Deep residual learning" not in "\n".join(b for _, b in secs.prose_items())  # references excluded
    assert "3.1 Dataset" not in secs.get("methodology")                                   # sub-heading removed


def test_summary_lengths_and_extractiveness():
    text = clean_text(SAMPLE)
    secs = detect_sections(text)
    sents = [Sentence(s, c) for c, b in secs.prose_items() for s in split_sentences(b)]
    ranked = rank_sentences(sents)
    s100, s250 = select(ranked, 100), select(ranked, 250)
    n100, n250 = len(s100.split()), len(s250.split())
    assert 60 <= n100 <= 115 and n250 > n100 and n250 <= 280
    flat = re.sub(r"\s+", " ", text)
    for sent in split_sentences(s100):
        assert sent in flat                      # every sentence is copied from the paper
    assert "Acknowledgements" not in s250


def test_section_summaries():
    out = summarize_sections(detect_sections(clean_text(SAMPLE)))
    assert out["methodology"] and out["results"] and out["conclusion"]


def test_key_info():
    text = clean_text(SAMPLE)
    ki = extract_key_info(text, detect_sections(text))
    assert ki.title.startswith("Deep Learning for Early Plant Disease")
    assert "Anita Sharma" in ki.authors and "Priya Nair" in ki.authors
    assert ki.year == 2023
    assert "PlantVillage" in ki.datasets
    assert "ResNet-50" in ki.models
    assert any(n.lower() == "accuracy" and v == "96.4%" for n, v in ki.metric_values)
    assert ki.problem and "problem" in ki.problem.lower()
    assert 1 <= len(ki.findings) <= 5


def test_gaps():
    text = clean_text(SAMPLE)
    g = find_gaps(text, detect_sections(text))
    assert g.source == "stated sections"
    assert any("laboratory" in s for s in g.limitations)
    assert any("future work" in s.lower() or "further research" in s.lower() for s in g.future_work)


def test_escape_markdown_neutralises_markup():
    nasty = "![x](http://evil.example/p.png) www.evil.example u@evil.example [a](javascript:1) $$x$$ :red[hi] <script>alert(1)</script>"
    out = escape_markdown(nasty)
    assert not re.search(r"(?<!\\)[\[\]()<>$:]", out)
    assert "http://" not in out and "www\\." not in out
    assert re.sub(r"\\(.)", r"\1", out).replace("\u200b", "") == nasty


def test_tiny_and_odd_inputs_do_not_crash():
    assert select(rank_sentences([]), 100) == ""
    assert select(rank_sentences([Sentence("Short one.")]), 100) == ""
    secs = detect_sections("just some words without any headings at all " * 20)
    assert not secs.has_structure and find_gaps("x", secs).source == "none"
