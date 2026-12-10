import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import io, zipfile
import pytest
from core.config import LIMITS
from core.validators import ValidationError, validate_batch, validate_upload
from tests.helpers import make_docx, make_pdf, make_zip_bomb_docx


def test_accepts_valid_files():
    assert validate_upload("a.pdf", make_pdf()).ext == ".pdf"
    assert validate_upload("a.docx", make_docx()).ext == ".docx"
    assert validate_upload("a.txt", b"hello world " * 30).ext == ".txt"


def test_rejects_unsupported_extension():
    with pytest.raises(ValidationError):
        validate_upload("malware.exe", b"MZ\x90\x00")
    with pytest.raises(ValidationError):
        validate_upload("noext", b"abc")


def test_rejects_fake_pdf_and_docx():
    with pytest.raises(ValidationError):
        validate_upload("evil.pdf", b"MZ\x90\x00 this is an executable")
    with pytest.raises(ValidationError):
        validate_upload("evil.docx", b"not a zip at all")
    plain_zip = io.BytesIO()
    with zipfile.ZipFile(plain_zip, "w") as z:
        z.writestr("hello.txt", "hi")
    with pytest.raises(ValidationError):
        validate_upload("zip.docx", plain_zip.getvalue())


def test_rejects_binary_txt_empty_and_oversize():
    with pytest.raises(ValidationError):
        validate_upload("a.txt", b"abc\x00def")
    with pytest.raises(ValidationError):
        validate_upload("a.txt", b"")
    with pytest.raises(ValidationError):
        validate_upload("a.txt", b"a" * (LIMITS.max_file_bytes + 1))


def test_rejects_zip_bomb_docx():
    with pytest.raises(ValidationError):
        validate_upload("bomb.docx", make_zip_bomb_docx())


def test_rejects_macro_docx():
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w") as z:
        z.writestr("[Content_Types].xml", "<x/>")
        z.writestr("word/document.xml", "<x/>")
        z.writestr("word/vbaProject.bin", "x")
    with pytest.raises(ValidationError):
        validate_upload("macro.docx", bio.getvalue())


def test_path_traversal_name_is_neutralised():
    v = validate_upload("../../etc/passwd.txt", b"hello world " * 30)
    assert "/" not in v.name and ".." not in v.name


def test_batch_limits_duplicates_and_errors():
    data = b"hello world " * 30
    valid, errors = validate_batch([("a.txt", data), ("b.txt", data), ("c.exe", b"x")])
    assert len(valid) == 1 and len(errors) == 2
    many = [(f"{i}.txt", data + str(i).encode()) for i in range(LIMITS.max_files + 3)]
    valid, errors = validate_batch(many)
    assert len(valid) == LIMITS.max_files and errors
