"""Reading view: the summary's sentences are marked in context, text stays escaped, limits hold."""
import sys, pathlib, re, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from dataclasses import replace
from core.custom_summary import ensure_summary
from core.pipeline import analyze_document
from core.preprocess import split_sentences
from core.reading import (MAX_PARAGRAPHS, build_reading_view, sections_available)
from core.security import md_highlight
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.ui_stub import FakeUpload, installed, run_app

ROOT = pathlib.Path(__file__).resolve().parents[1]
A = analyze_document(validate_upload("p.txt", SAMPLE.encode()))


def _marked_text(view):
    return " ".join(t.strip() for b in view.blocks for p in b.paragraphs for t, hit in p if hit)


def test_every_summary_sentence_is_found_and_marked_in_context():
    for n in (100, 250, 500):
        view = build_reading_view(A, A.summaries[n])
        assert view.summary_sentences == view.summary_found > 0
        marked = _marked_text(view)
        for s in split_sentences(A.summaries[n]):
            assert s in marked, s
        assert view.marked >= view.summary_sentences and not view.truncated


def test_unmarked_text_is_also_shown_and_sections_are_labelled():
    view = build_reading_view(A, A.summaries[100])
    shown = " ".join(t for b in view.blocks for p in b.paragraphs for t, _ in p)
    assert "Farmers in rural regions" in shown or "Agriculture feeds billions" in shown
    assert [b.label for b in view.blocks][:2] == ["Abstract", "Introduction"]
    assert [c for c, _ in sections_available(A)][:2] == ["abstract", "introduction"]
    assert any(not hit for b in view.blocks for p in b.paragraphs for _, hit in p)


def test_markdown_bold_never_starts_or_ends_with_a_space():
    view = build_reading_view(A, A.summaries[250])
    seen_bold = False
    for b in view.blocks:
        for p in b.paragraphs:
            for t, hit in p:
                assert not hit or t == t.strip()          # Markdown cannot bold text that starts or ends with a space
            md = md_highlight(p)
            assert md.count("**") % 2 == 0
            seen_bold = seen_bold or "**" in md
    assert seen_bold


def test_single_section_filter_and_custom_length():
    only = build_reading_view(A, A.summaries[250], "results")
    assert [b.canon for b in only.blocks] == ["results"]
    custom = ensure_summary(A, 90)
    assert build_reading_view(A, custom).summary_found >= 1


def test_paper_without_sections_is_one_block_and_empty_input_is_safe():
    flat = analyze_document(validate_upload("f.txt", ("A plain paragraph about leaves and disease detection methods. " * 40).encode()))
    v = build_reading_view(flat, flat.summaries[100])
    assert len(v.blocks) == 1 and v.blocks[0].label in ("Text",)
    empty = build_reading_view(replace(A, section_text=[], body_text="", text=""), "")
    assert empty.blocks == [] and empty.summary_sentences == 0 and empty.marked == 0


def test_size_limits_truncate_instead_of_flooding_the_page():
    big = replace(A, section_text=[("results", " ".join(f"This is a fairly long sentence number {i} about leaves and plants."
                                                        for i in range(30000)))])
    t = time.time()
    v = build_reading_view(big, "This is a fairly long sentence number 5 about leaves and plants.")
    assert v.truncated and sum(len(p) for b in v.blocks for p in b.paragraphs) <= MAX_PARAGRAPHS
    assert sum(len(t_) for b in v.blocks for p in b.paragraphs for t_, _ in p) <= 60000 and time.time() - t < 10


def test_ui_reading_tab_escapes_hostile_text_and_shows_marked_sentences():
    evil = ('<img src=x onerror=alert(1)> **bold** [click](http://evil.example/p) ' * 2)
    text = ("Abstract\nIn this paper we propose " + evil + " a method for detecting plant disease from leaf images today.\n"
            "1. Introduction\n" + ("Plant disease causes large crop losses every year around the world. " * 10) + evil +
            "\n2. Results\n" + ("Accuracy reached 95.2% on the test set of leaf images from many fields. " * 10))
    with installed() as st:
        st.uploads = [FakeUpload("evil.txt", text.encode())]
        assert run_app(ROOT, st) is None
        reading = [t for m, t in st.texts() if "<img" in t or "img src" in t]
        assert reading and not [t for t in reading if re.search(r"(?<!\\)<img", t) or re.search(r"(?<!\\)\]\(", t)]
        assert any("shown in bold" in a[0] for a, _ in st.called("caption"))
        assert any(t.startswith("**") for _, t in st.texts() if "Plant disease" in t or "Accuracy" in t)


def test_ui_reading_tab_follows_the_custom_summary_length():
    with installed() as st:
        st.session_state.want_samples = True
        st.session_state.summary_len = "Custom"
        st.session_state.summary_custom_words = 120
        assert run_app(ROOT, st) is None
        assert any("your 120-word summary" in a[0].replace("\\", "") for a, _ in st.called("caption"))
