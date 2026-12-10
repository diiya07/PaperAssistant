"""Optional OCR: not-installed path, limits, hostile input, and (when Tesseract exists) the real engine."""
import pytest
import sys, pathlib, io, os, subprocess, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from dataclasses import replace
from core import extractors, ocr
from core.config import LIMITS
from core.extractors import ExtractionError, extract_text
from core.validators import ValidatedFile

PDF = ValidatedFile("scan.pdf", ".pdf", "0" * 64, b"%PDF-1.4\n" + b"0" * 100)


class patched:
    """Temporarily replace attributes (the shim and real pytest both run this)."""
    def __init__(self, obj, **kw):
        self.obj, self.kw, self.old = obj, kw, {}

    def __enter__(self):
        for k, v in self.kw.items():
            self.old[k] = getattr(self.obj, k)
            setattr(self.obj, k, v)

    def __exit__(self, *a):
        for k, v in self.old.items():
            setattr(self.obj, k, v)


def _proc(code=0, out=b"text"):
    return subprocess.CompletedProcess([], code, out, b"")


def _pages(n):
    return lambda data, max_pages, dpi, side: (iter([b"png"] * min(n, max_pages)), n)


def test_language_setting_is_validated():
    assert ocr.language() == "eng"
    old = os.environ.get("OCR_LANG")
    try:
        for good in ("deu", "eng+deu", "chi_sim"):
            os.environ["OCR_LANG"] = good
            assert ocr.language() == good
        for bad in ("eng;rm -rf /", "../x", "en", "ENG+", "eng+deu+fra+spa+ita", "$(id)"):
            os.environ["OCR_LANG"] = bad
            assert ocr.language() == "eng", bad
    finally:
        os.environ.pop("OCR_LANG", None) if old is None else os.environ.__setitem__("OCR_LANG", old)


def test_not_installed_gives_todays_message_plus_install_steps():
    with patched(ocr, tesseract_path=lambda: None), patched(extractors, _extract_pdf=lambda d: ("", 3, None)):
        assert ocr.is_available() is False
        try:
            extract_text(PDF)
            raise AssertionError("should have raised")
        except ExtractionError as e:
            msg = str(e)
    assert "Scanned PDFs (images) are not supported." in msg
    for needle in ("Tesseract", "brew install tesseract", "apt install tesseract-ocr", "UB-Mannheim"):
        assert needle in msg


def test_ocr_png_uses_no_shell_and_safe_arguments():
    seen = {}

    def runner(cmd, **kw):
        seen.update(cmd=cmd, **kw)
        return _proc(0, b"Hello \x00world\x07")
    with patched(ocr, tesseract_path=lambda: "/usr/bin/tesseract"):
        out = ocr.ocr_png(b"png", "eng", 5, runner)
    assert out == "Hello world"                                      # control characters removed
    assert seen["cmd"] == ["/usr/bin/tesseract", "stdin", "stdout", "-l", "eng", "--psm", "3"]
    assert seen["shell"] is False and seen["input"] == b"png" and seen["timeout"] == 5
    assert {"PATH", "OMP_THREAD_LIMIT"} <= set(seen["env"]) <= {"PATH", "OMP_THREAD_LIMIT", "SYSTEMROOT"}   # nothing else leaks in
    with patched(ocr, tesseract_path=lambda: "/usr/bin/tesseract"):
        ocr.ocr_png(b"png", "eng; rm -rf /", 5, runner)
    assert seen["cmd"][5 - 1] == "eng"                              # a bad language falls back to English


def test_ocr_png_errors_are_user_safe():
    def boom(kind):
        def r(cmd, **kw):
            if kind == "timeout":
                raise subprocess.TimeoutExpired(cmd, 1)
            if kind == "os":
                raise OSError("secret path")
            return _proc(1, b"SECRET PAGE TEXT")
        return r
    with patched(ocr, tesseract_path=lambda: "/x/tesseract"):
        for kind in ("timeout", "os", "fail"):
            try:
                ocr.ocr_png(b"png", "eng", 5, boom(kind))
                raise AssertionError(kind)
            except ocr.OCRError as e:
                assert "SECRET" not in str(e) and "secret" not in str(e)
        try:
            ocr.ocr_png(b"x" * (ocr.MAX_PNG_BYTES + 1), "eng", 5, boom("fail"))
            raise AssertionError("size")
        except ocr.OCRError as e:
            assert "too large" in str(e)


def test_page_limit_time_budget_and_character_cap():
    rec = lambda png, lang, t: "word " * 10
    r = ocr.ocr_pdf(b"x", "eng", _pages(40), rec)
    assert r.pages_read == LIMITS.ocr_max_pages and r.pages_total == 40 and r.stopped == "page limit"
    assert "25 of 40 pages" in r.note and "Stopped early: page limit" in r.note

    with patched(ocr, LIMITS=replace(LIMITS, ocr_max_seconds=2)):
        slow = lambda png, lang, t: (time.sleep(0.8), "text here")[1]
        r = ocr.ocr_pdf(b"x", "eng", _pages(10), slow)
    assert r.stopped == "time budget" and 1 <= r.pages_read < 10

    with patched(ocr, LIMITS=replace(LIMITS, max_extracted_chars=100)):
        r = ocr.ocr_pdf(b"x", "eng", _pages(10), lambda p, l, t: "x" * 60)
    assert r.stopped == "character limit" and r.pages_read == 2

    seen = []
    ocr.ocr_pdf(b"x", "eng", _pages(3), lambda p, l, t: (seen.append(t), "ok")[1])
    assert all(t <= LIMITS.ocr_page_seconds for t in seen)


def test_failed_pages_are_skipped_and_total_failure_is_reported():
    n = {"i": 0}

    def flaky(png, lang, t):
        n["i"] += 1
        if n["i"] == 2:
            raise ocr.OCRError("OCR took too long on a page.")
        return "fine"
    r = ocr.ocr_pdf(b"x", "eng", _pages(3), flaky)
    assert (r.pages_read, r.pages_failed) == (2, 1)

    def always(png, lang, t):
        raise ocr.OCRError("OCR failed on a page. Check that the OCR language data is installed.")
    try:
        ocr.ocr_pdf(b"x", "eng", _pages(2), always)
        raise AssertionError("should raise")
    except ocr.OCRError as e:
        assert "language data" in str(e)
    try:
        ocr.ocr_pdf(b"x", "eng", _pages(0), always)
        raise AssertionError("should raise")
    except ocr.OCRError as e:
        assert "No pages" in str(e)


def test_extract_text_uses_ocr_for_scanned_pdfs_and_reports_it():
    text = "Plant disease detection with deep learning. " * 12
    fake = ocr.OCRResult(text, 3, 3, 0, "")
    with patched(ocr, tesseract_path=lambda: "/x", ocr_pdf=lambda data: fake), \
            patched(extractors, _extract_pdf=lambda d: ("", 3, None)):
        doc = extract_text(PDF)
    assert doc.text.startswith("Plant disease") and doc.pages == 3
    assert doc.notes == ("Read with OCR (3 of 3 pages). OCR can contain recognition errors.",)


def test_pdf_with_a_text_layer_never_triggers_ocr():
    called = []
    good = "A normal paper text layer with plenty of readable words. " * 10
    with patched(ocr, tesseract_path=lambda: "/x", ocr_pdf=lambda d: called.append(1)), \
            patched(extractors, _extract_pdf=lambda d: (good, 3, None)):
        doc = extract_text(PDF)
    assert not called and doc.notes == ()


def test_ocr_failures_become_clear_messages_without_leaking():
    def run(fn):
        with patched(ocr, tesseract_path=lambda: "/x", ocr_pdf=fn), patched(extractors, _extract_pdf=lambda d: ("", 3, None)):
            try:
                extract_text(PDF)
            except ExtractionError as e:
                return str(e)
        raise AssertionError("no error")

    def failing(data):
        raise ocr.OCRError("OCR took too long on a page.")

    def crashing(data):
        raise RuntimeError("/home/user/secret.pdf page text")
    m1, m2 = run(failing), run(crashing)
    assert "OCR was tried but failed: OCR took too long" in m1
    assert "OCR was tried but failed." in m2 and "secret" not in m2
    tiny = ocr.OCRResult("ab", 1, 1, 0, "")
    assert "OCR found almost no readable text either" in run(lambda d: tiny)


def test_pipeline_carries_the_ocr_note():
    from core.pipeline import analyze_document
    from tests.sample_paper import SAMPLE
    fake = ocr.OCRResult(SAMPLE, 2, 2, 0, "")
    with patched(ocr, tesseract_path=lambda: "/x", ocr_pdf=lambda d: fake), patched(extractors, _extract_pdf=lambda d: ("", 2, None)):
        a = analyze_document(PDF)
    assert a.notes and a.notes[0].startswith("Read with OCR (2 of 2 pages)") and a.word_count > 100


# ------------------------------------------------------------ real Tesseract (skipped when it is not installed)
def _png(lines, size=34):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (1400, 700), "white")
    d, f = ImageDraw.Draw(img), ImageFont.load_default(size=size)
    for i, line in enumerate(lines):
        d.text((60, 60 + i * 60), line, fill="black", font=f)
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


def test_real_tesseract_reads_a_page_and_writes_no_temp_files():
    if not ocr.is_available():
        pytest.skip("Tesseract is not installed")
    tmp = tempfile.gettempdir()
    before = set(os.listdir(tmp))
    out = ocr.ocr_png(_png(["Plant disease detection with deep learning", "We propose a convolutional network."]))
    assert "Plant disease detection" in out and "convolutional" in out
    assert set(os.listdir(tmp)) - before == set()


def test_real_tesseract_multi_page_and_hostile_images():
    if not ocr.is_available():
        pytest.skip("Tesseract is not installed")
    pages = [_png([f"Page {i} has results of the study."]) for i in range(1, 4)]
    r = ocr.ocr_pdf(b"x", "eng", lambda d, mp, dpi, side: (iter(pages), 3))
    assert r.pages_read == 3 and "Page 3" in r.text
    for junk in (b"", b"not an image", os.urandom(5000), b"\x89PNG\r\n\x1a\n" + b"0" * 100):
        try:
            ocr.ocr_png(junk)
        except ocr.OCRError:
            pass
