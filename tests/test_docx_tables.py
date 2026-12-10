"""DOCX tables are part of the analysed text (results tables carry the metrics)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import io

from docx import Document

from core.extractors import MAX_CELL_CHARS, MAX_TABLE_ROWS, extract_text
from core.pipeline import analyze_document
from core.validators import validate_upload

PARAS = [
    "Transformer-Based Sentiment Classification of Movie Reviews", "Meera Iyer and Karan Patel",
    "Department of Information Technology, Example Institute, India", "Published 2022", "Abstract",
    "Understanding opinions in online reviews is important for recommendation systems and market research. "
    "In this paper we propose a sentiment classifier based on a pre-trained BERT encoder fine-tuned on movie "
    "reviews. We evaluated the model on the IMDb dataset and compared it with an LSTM baseline.",
    "1. Introduction",
    "Millions of people write reviews about films every day, and companies want to understand these opinions "
    "automatically. This paper addresses the problem of classifying the sentiment of long reviews.",
    "2. Results", "Table 1 reports the test results of both models on the IMDb dataset.",
]


def _docx(rows, merged_title=None, tail="3. Conclusion"):
    d = Document()
    for p in PARAS:
        d.add_paragraph(p)
    if rows:
        t = d.add_table(rows=len(rows), cols=len(rows[0]))
        for i, r in enumerate(rows):
            for j, v in enumerate(r):
                t.cell(i, j).text = v
    if merged_title:
        t2 = d.add_table(rows=1, cols=3)
        t2.cell(0, 0).merge(t2.cell(0, 2)).text = merged_title
    d.add_paragraph(tail)
    d.add_paragraph("We conclude that fine-tuned transformers clearly outperform recurrent baselines.")
    b = io.BytesIO()
    d.save(b)
    return validate_upload("t.docx", b.getvalue())


RESULTS = [["Model", "Accuracy", "F1"], ["BERT", "93.1%", "0.92"], ["LSTM", "87.4%", "0.86"]]


def test_table_text_is_extracted_in_document_order():
    text = extract_text(_docx(RESULTS)).text
    assert "BERT: Accuracy 93.1%, F1 0.92." in text
    assert "LSTM: Accuracy 87.4%, F1 0.86." in text
    assert text.index("Table 1 reports") < text.index("BERT: Accuracy") < text.index("3. Conclusion")


def test_metrics_in_a_table_are_detected_and_sections_survive():
    a = analyze_document(_docx(RESULTS))
    values = {(n.lower(), v) for n, v in a.key_info.metric_values}
    assert {("accuracy", "93.1%"), ("f1", "0.92"), ("accuracy", "87.4%"), ("f1", "0.86")} <= values
    assert "results" in a.sections_found and "conclusion" in a.sections_found


def test_headerless_and_merged_tables_do_not_duplicate_or_crash():
    text = extract_text(_docx([["12", "45", "90"], ["13", "46", "91"]], merged_title="Training time (minutes)")).text
    assert "12 | 45 | 90" in text                      # numeric first row is not mistaken for a header
    assert text.count("Training time (minutes)") == 1   # a merged cell is reported once


def test_table_size_is_capped():
    rows = [["Model", "Score"]] + [[f"M{i}", "9" * 500] for i in range(MAX_TABLE_ROWS + 50)]
    text = extract_text(_docx(rows)).text
    assert text.count("Score ") <= MAX_TABLE_ROWS
    assert "9" * (MAX_CELL_CHARS + 1) not in text


def test_hostile_cell_text_stays_plain_text():
    rows = [["Model", "Accuracy"], ["[x](http://evil.test) <img src=x>", "=1+1"]]
    a = analyze_document(_docx(rows))                  # must not crash; escaping happens at display time
    assert a.text and "evil.test" in a.text
