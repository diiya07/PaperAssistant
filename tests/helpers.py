import io, zipfile
from docx import Document
from tests.sample_paper import SAMPLE


def make_docx(text: str = SAMPLE) -> bytes:
    d = Document()
    for line in text.split("\n"):
        d.add_paragraph(line)
    bio = io.BytesIO()
    d.save(bio)
    return bio.getvalue()


def make_pdf(text: str = SAMPLE) -> bytes:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    bio = io.BytesIO()
    c = canvas.Canvas(bio, pagesize=A4)
    y = 800
    for line in text.split("\n"):
        c.drawString(40, y, line[:110]); y -= 14
        if y < 40:
            c.showPage(); y = 800
    c.save()
    return bio.getvalue()


def make_zip_bomb_docx() -> bytes:
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<x/>")
        z.writestr("word/document.xml", b"\x00" * (60 * 1024 * 1024))
    return bio.getvalue()
