"""Text extraction from validated files (PyMuPDF, python-docx, plain text)."""
from __future__ import annotations

import io
import re
import time
from dataclasses import dataclass
from typing import Optional

from core.config import LIMITS
from core.security import get_logger, strip_control_chars
from core.validators import ValidatedFile, ValidationError, decode_text

log = get_logger()


class ExtractionError(Exception):
    """Raised with a user-safe message."""


@dataclass
class ExtractedDoc:
    name: str
    text: str
    pages: Optional[int]
    meta_title: Optional[str]
    truncated: bool
    notes: tuple = ()          # short messages for the person, e.g. "Read with OCR (3 of 3 pages)"


def _extract_pdf(data: bytes):
    try:
        import fitz  # PyMuPDF
    except ImportError:
        raise ExtractionError("PDF support is not installed on this server (PyMuPDF).")
    doc = fitz.open(stream=data, filetype="pdf")
    try:
        if doc.needs_pass or doc.is_encrypted:
            raise ExtractionError("This PDF is password-protected. Remove the password and try again.")
        if doc.page_count > LIMITS.max_pdf_pages:
            raise ExtractionError(f"This PDF has more than {LIMITS.max_pdf_pages} pages.")
        parts, total, started = [], 0, time.monotonic()
        for page in doc:
            if time.monotonic() - started > LIMITS.max_extract_seconds:
                raise ExtractionError("This PDF took too long to read. Try a simpler or smaller file.")
            chunk = page.get_text("text")
            parts.append(chunk)
            total += len(chunk)
            if total > LIMITS.max_extracted_chars * 1.2:
                break
        title = (doc.metadata or {}).get("title")
        return "\n".join(parts), doc.page_count, title
    finally:
        doc.close()


_NUMERIC_CELL = re.compile(r"^[\d.,%\s\u00b1+\-\u2212/]*$")
MAX_TABLE_ROWS = 200
MAX_TABLE_COLS = 12
MAX_CELL_CHARS = 200


def _clean_cell(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()[:MAX_CELL_CHARS]


def _table_rows(table) -> list:
    """Cell text per row. Merged cells appear once; empty rows are dropped; size is capped."""
    rows = []
    for row in table.rows[:MAX_TABLE_ROWS]:
        seen, cells = set(), []
        for cell in row.cells[:MAX_TABLE_COLS * 2]:
            if id(cell._tc) in seen:              # a merged cell is reported once per grid column
                continue
            seen.add(id(cell._tc))
            cells.append(_clean_cell(cell.text))
        if any(cells):
            rows.append(cells[:MAX_TABLE_COLS])
    return rows


def _table_lines(table) -> list:
    """Turn a Word table into text lines the analysers can use.

    A table with a header row becomes one sentence-like line per data row, for example
    "ResNet-50: Accuracy 96.4%, F1 0.95." so metric detection and Q&A retrieval can read results tables.
    Tables without a text header row become plain " | " separated lines.
    """
    rows = _table_rows(table)
    if not rows:
        return []
    header = rows[0]
    has_header = (len(rows) >= 2 and len(header) >= 2 and all(header)
                  and not any(_NUMERIC_CELL.match(c) for c in header))
    if not has_header:
        return [" | ".join(c for c in r if c) for r in rows]
    lines = []
    for r in rows[1:]:
        label = r[0] if r else ""
        pairs = [f"{h} {v}" for h, v in zip(header[1:], r[1:]) if v]
        if label and pairs:
            lines.append(f"{label}: " + ", ".join(pairs) + ".")
        elif pairs or label:
            lines.append(" | ".join(c for c in r if c))
    return lines


def _extract_docx(data: bytes):
    """Paragraphs AND tables, in document order (a table's caption stays next to its table).

    Headers, footers, footnotes and text boxes are left out on purpose: they hold page furniture
    (running titles, page numbers) that would pollute summaries.
    """
    from docx import Document
    from docx.oxml.ns import qn
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    doc = Document(io.BytesIO(data))
    parts, total = [], 0
    for child in doc.element.body.iterchildren():
        if child.tag == qn("w:p"):
            lines = [Paragraph(child, doc).text]
        elif child.tag == qn("w:tbl"):
            lines = _table_lines(Table(child, doc))
        else:
            continue
        for line in lines:
            parts.append(line)
            total += len(line)
        if total > LIMITS.max_extracted_chars * 1.2:
            break
    title = doc.core_properties.title or None
    return "\n".join(parts), None, title


_NO_TEXT = "Almost no text could be extracted. Scanned PDFs (images) are not supported."


def _ocr_fallback(data: bytes):
    from core import ocr
    if not ocr.is_available():
        raise ExtractionError(_NO_TEXT + " " + ocr.install_hint())
    try:
        result = ocr.ocr_pdf(data)
    except ocr.OCRError as exc:
        raise ExtractionError(f"{_NO_TEXT} OCR was tried but failed: {exc}")
    except Exception as exc:                                # never leak page content or paths
        log.error("ocr crashed: %s", type(exc).__name__)
        raise ExtractionError(f"{_NO_TEXT} OCR was tried but failed.")
    return result.text, [result.note]


def extract_text(vf: ValidatedFile) -> ExtractedDoc:
    try:
        if vf.ext == ".pdf":
            text, pages, title = _extract_pdf(vf.data)
        elif vf.ext == ".docx":
            text, pages, title = _extract_docx(vf.data)
        else:
            text, pages, title = decode_text(vf.data), None, None
    except (ExtractionError, ValidationError):
        raise
    except Exception as exc:  # parser crash: log type only, never content
        log.error("extraction failed (%s): %s", vf.ext, type(exc).__name__)
        raise ExtractionError("The file could not be read. It may be corrupted.")

    notes: list = []
    if vf.ext == ".pdf" and len(strip_control_chars(text).strip()) < LIMITS.min_extracted_chars:
        text, notes = _ocr_fallback(vf.data)               # a scanned PDF: OCR if installed, else a clear message

    text = strip_control_chars(text)
    truncated = len(text) > LIMITS.max_extracted_chars
    if truncated:
        text = text[: LIMITS.max_extracted_chars]
    if len(text.strip()) < LIMITS.min_extracted_chars:
        raise ExtractionError(_NO_TEXT + (" OCR found almost no readable text either." if notes else ""))
    title = strip_control_chars(title).strip()[:200] if title else None
    return ExtractedDoc(vf.name, text, pages, title, truncated, tuple(notes))
