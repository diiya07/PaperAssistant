"""Word download of selected content and the removed 'reviewed' status."""
import io
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.export_docx import build_selected_docx
from ui.welcome import kpi_cards


def test_selected_docx_contains_only_the_chosen_content():
    from docx import Document
    data = build_selected_docx([{"title": "Paper A", "sections": [
        {"heading": "Summary", "body": "First line.\n\nSecond line."}, {"heading": "Gaps", "body": ["one", "two"]}]}])
    assert data[:2] == b"PK"
    text = "\n".join(p.text for p in Document(io.BytesIO(data)).paragraphs)
    assert "Paper A" in text and "Second line." in text and "two" in text
    with pytest.raises(ValueError):
        build_selected_docx([])


def test_kpi_cards_no_longer_mention_review_status():
    html = kpi_cards(3)
    assert "Reviewed" not in html and "reading time" not in html.lower() and "Words analyzed" not in html and "Papers loaded" in html


def test_status_feature_is_gone():
    assert not (ROOT / "ui" / "notes.py").exists()
    for f in (ROOT / "app.py", ROOT / "ui" / "sidebar.py"):
        assert "paper_status" not in f.read_text(encoding="utf-8")
