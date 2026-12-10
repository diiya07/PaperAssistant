"""At-a-glance card: copied from the paper, honest about what is missing, escaped in every output."""
import sys, pathlib, io, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dataclasses import replace
from docx import Document
from core.pipeline import analyze_document
from core.summary_card import MAX_CHARS, NOT_FOUND, build_card, card_to_docx, card_to_markdown
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.test_ui_smoke import HOSTILE, _unescaped_markup
from tests.ui_stub import FakeUpload, installed, run_app

A = analyze_document(validate_upload("a.txt", SAMPLE.encode()))
NORM = lambda t: " ".join(t.split())


def test_sample_card_has_every_row_filled_from_the_paper():
    card = build_card(A)
    assert [r.label for r in card.rows] == ["Problem", "Method", "Data", "Results", "Limitations", "Contributions"]
    assert all(r.found and r.text != NOT_FOUND for r in card.rows)
    rows = {r.label: r.text for r in card.rows}
    assert "PlantVillage" in rows["Data"] and "ResNet-50" in rows["Method"] or "CNN" in rows["Method"]
    assert "96.4" in rows["Results"] and card.title == "a"


def test_sentences_on_the_card_are_copied_from_the_paper():
    source = NORM(A.text)
    for r in build_card(A).rows:
        if r.label in ("Problem", "Limitations", "Contributions"):
            for sent in re.split(r"(?<=[.!?])\s+", r.text):
                assert NORM(sent) in source, (r.label, sent)
    assert all(len(r.text) <= MAX_CHARS * 2 + 200 for r in build_card(A).rows)


def test_missing_information_is_stated_not_invented():
    flat = analyze_document(validate_upload("f.txt", ("A plain paragraph about leaves and light with nothing structured in it. " * 30).encode()))
    card = build_card(flat)
    missing = [r for r in card.rows if not r.found]
    assert missing and all(r.text == NOT_FOUND for r in missing)
    assert {r.label for r in missing} >= {"Data", "Limitations", "Contributions"}


def test_markdown_and_word_exports_contain_the_rows_and_neutralise_hostile_text():
    evil = "![x](http://evil.example/p.png) <script>alert(1)</script> `code` # head"
    a = replace(A, key_info=replace(A.key_info, title=evil, problem=evil, datasets=[evil], findings=[evil]), name=evil)
    card = build_card(a)
    md = card_to_markdown(a, card)
    for raw in ("![x]", "<script>", "`code`"):
        assert raw not in md
    assert not re.search(r"(?<!\\)\]\(", md) and "\n# head" not in md
    assert "**Problem.**" in card_to_markdown(A, build_card(A)) and "Check it against the paper" in md
    d = Document(io.BytesIO(card_to_docx(a, card)))
    text = "\n".join(p.text for p in d.paragraphs)
    assert "Problem" in text and "<script>" in text                      # Word keeps it as plain text, never as markup
    assert card_to_docx(replace(a, key_info=replace(a.key_info, problem="x\x00\x07\ufffe")), build_card(replace(a, key_info=replace(a.key_info, problem="x\x00\x07\ufffe"))))[:2] == b"PK"


def test_huge_values_are_shortened():
    big = replace(A, key_info=replace(A.key_info, problem="word " * 50000, datasets=["D" * 5000] * 3, findings=["F" * 90000]))
    card = build_card(big)
    assert all(len(r.text) < 3000 for r in card.rows)
    assert len(card_to_docx(big, card)) < 200_000


def _ui(upload=SAMPLE):
    with installed() as st:
        st.uploads = [FakeUpload("p.txt", upload.encode())]
        assert run_app(ROOT, st) is None
        return st


def test_ui_shows_the_card_with_downloads():
    st = _ui()
    texts = " ".join(t for _, t in st.texts())
    assert "At a glance" in texts and "**Problem**" in texts and "Nothing is written by a model" in texts
    d = {a[0]: k["data"] for a, k in st.called("download_button")}
    assert d["Card (Markdown)"].startswith("# ") and d["Card (Word)"][:2] == b"PK"


def test_ui_card_text_from_a_hostile_paper_is_escaped():
    st = _ui(HOSTILE)
    bad = [(m, t[:60]) for m, t in st.texts() if _unescaped_markup(t)]
    assert not bad, bad
