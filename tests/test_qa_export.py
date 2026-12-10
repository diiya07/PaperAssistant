"""Markdown download of the Q&A history."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from core.qa_export import MAX_EXCERPT_CHARS, QAEntry, build_qa_markdown
from core.qa_sources import Source


def _entry(q="What accuracy?", a="96.4% [1]", text="The model reached 96.4%.", cited=True, closest=True):
    return QAEntry(q, a, [Source(1, "Results", text, cited, closest)])


def test_history_is_written_oldest_first_with_sources():
    md = build_qa_markdown("paper.pdf", [_entry("Second?"), _entry("First?")])     # session keeps newest first
    assert md.index("First?") < md.index("Second?")
    assert "## 1. First?" in md and "Excerpt 1, Results (cited in the answer, closest wording match)" in md
    assert "2 question(s)" in md and "can be wrong" in md


def test_empty_history():
    assert "No questions were asked yet." in build_qa_markdown("p", [])


def test_hostile_text_is_neutralised():
    evil = "![x](http://evil/p.png) <script>alert(1)</script> [l](javascript:x) `code` # head"
    md = build_qa_markdown(evil, [_entry(q=evil, a=evil, text=evil)])
    import re
    for raw in ("![x]", "<script>", "`code`"):
        assert raw not in md
    assert not re.search(r"(?<!\\)\]\(", md) and not re.search(r"(?<!\\)[<`]", md)      # no unescaped link or tag syntax
    assert "\n# head" not in md and "\\<script\\>" in md


def test_long_excerpts_are_cut():
    md = build_qa_markdown("p", [_entry(text="a " * 5000)])
    assert len(md) < MAX_EXCERPT_CHARS + 1500


def test_flags_off_show_no_badge():
    assert "(cited" not in build_qa_markdown("p", [_entry(cited=False, closest=False)])
