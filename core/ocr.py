"""Optional OCR for scanned PDFs (local, in memory).

Design
  * Uses the Tesseract program if it is installed. Nothing else is needed in Python: pages are drawn to PNG bytes in
    memory by PyMuPDF (already a core dependency) and sent to `tesseract stdin stdout`, so no file is written by us.
    (pytesseract and ocrmypdf both write temporary files, which would break the "never written to disk" rule.)
  * If Tesseract is missing, `is_available()` is False and the caller shows the install instructions.
  * Limits: page count, total time, time per page, image size and extracted characters.
  * No shell is used; the language is checked against a strict pattern; Tesseract runs with a minimal environment.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from typing import Callable, Iterable, Iterator, Optional, Tuple

from core.config import LIMITS
from core.security import get_logger, get_secret, strip_control_chars

log = get_logger()

DEFAULT_LANG = "eng"
_LANG_RE = re.compile(r"^[a-z]{3}(?:_[a-z]{2,8})?(?:\+[a-z]{3}(?:_[a-z]{2,8})?){0,3}$")
MAX_PNG_BYTES = 25 * 1024 * 1024


class OCRError(Exception):
    """Raised with a user-safe message."""


@dataclass(frozen=True)
class OCRResult:
    text: str
    pages_read: int
    pages_total: int
    pages_failed: int
    stopped: str            # "", "page limit", "time budget" or "character limit"

    @property
    def note(self) -> str:
        msg = f"Read with OCR ({self.pages_read} of {self.pages_total} pages). OCR can contain recognition errors."
        if self.stopped:
            msg += f" Stopped early: {self.stopped}."
        return msg


# ------------------------------------------------------------------ availability
def tesseract_path() -> Optional[str]:
    return shutil.which("tesseract")


def is_available() -> bool:
    return tesseract_path() is not None


def install_hint() -> str:
    return ("To read scanned PDFs, install the free Tesseract OCR program and restart the app. "
            "Windows: https://github.com/UB-Mannheim/tesseract/wiki (tick 'Add to PATH'). "
            "macOS: brew install tesseract. Ubuntu/Debian: sudo apt install tesseract-ocr.")


def language() -> str:
    """OCR language from the OCR_LANG setting, default English. Invalid values fall back to English."""
    value = (get_secret("OCR_LANG") or DEFAULT_LANG).strip().lower()
    return value if _LANG_RE.match(value) else DEFAULT_LANG


# ------------------------------------------------------------------ one image
def ocr_png(png: bytes, lang: str = DEFAULT_LANG, timeout: float = 30,
            runner: Optional[Callable[..., "subprocess.CompletedProcess"]] = None) -> str:
    """Text of one PNG image. Raises OCRError on failure; the message never contains image or page content."""
    exe = tesseract_path()
    if exe is None and runner is None:
        raise OCRError("Tesseract is not installed.")
    if not _LANG_RE.match(lang or ""):
        lang = DEFAULT_LANG
    if len(png) > MAX_PNG_BYTES:
        raise OCRError("A page image was too large to read.")
    env = {"PATH": os.environ.get("PATH", ""), "OMP_THREAD_LIMIT": "1"}
    if os.environ.get("SYSTEMROOT"):                      # Windows programs often fail to start without it
        env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    try:
        proc = (runner or subprocess.run)(
            [exe or "tesseract", "stdin", "stdout", "-l", lang, "--psm", "3"],
            input=png, capture_output=True, timeout=max(1, timeout), env=env, shell=False, check=False)
    except subprocess.TimeoutExpired:
        raise OCRError("OCR took too long on a page.")
    except OSError:
        raise OCRError("Tesseract could not be started.")
    if proc.returncode != 0:
        raise OCRError("OCR failed on a page. Check that the OCR language data is installed.")
    return strip_control_chars(proc.stdout.decode("utf-8", errors="replace"))


# ------------------------------------------------------------------ whole PDF
def render_pdf_pages(data: bytes, max_pages: int, dpi: int, max_side: int) -> Tuple[Iterator[bytes], int]:
    """Draw PDF pages to PNG bytes in memory with PyMuPDF. Returns (iterator, total page count)."""
    try:
        import fitz
    except ImportError:
        raise OCRError("PDF support is not installed on this server (PyMuPDF).")
    doc = fitz.open(stream=data, filetype="pdf")
    total = doc.page_count

    def gen() -> Iterator[bytes]:
        try:
            for i in range(min(total, max_pages)):
                page = doc[i]
                w, h = page.rect.width, page.rect.height
                zoom = min(dpi / 72.0, max_side / max(w, h, 1.0))
                yield page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False).tobytes("png")
        finally:
            doc.close()
    return gen(), total


def ocr_pdf(data: bytes, lang: Optional[str] = None,
            render: Callable[[bytes, int, int, int], Tuple[Iterable[bytes], int]] = render_pdf_pages,
            recognize: Callable[..., str] = ocr_png) -> OCRResult:
    """OCR a PDF held in memory. Stops at the page limit, time budget or character cap and says why."""
    lang = lang or language()
    pages, total = render(data, LIMITS.ocr_max_pages, LIMITS.ocr_dpi, LIMITS.ocr_max_pixels)
    started = time.monotonic()
    parts, chars, read, failed, stopped, last_error = [], 0, 0, 0, "", ""
    if total > LIMITS.ocr_max_pages:
        stopped = "page limit"
    for png in pages:
        left = LIMITS.ocr_max_seconds - (time.monotonic() - started)
        if left <= 1:
            stopped = "time budget"
            break
        try:
            text = recognize(png, lang, min(LIMITS.ocr_page_seconds, left))
        except OCRError as exc:
            failed += 1
            log.error("ocr page failed: %s", str(exc)[:60])
            last_error = str(exc)
            continue
        read += 1
        parts.append(text)
        chars += len(text)
        if chars > LIMITS.max_extracted_chars:
            stopped = "character limit"
            break
    if read == 0:
        raise OCRError(last_error if failed else "No pages could be read with OCR.")
    return OCRResult("\n".join(parts), read, total, failed, stopped)
