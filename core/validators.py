"""Upload validation. Runs BEFORE any parser touches the bytes.

Checks: extension allowlist, size, magic bytes (content must match the
extension), DOCX zip-bomb protection, and text decodability for TXT.
All ValidationError messages are safe to show to users.
"""
from __future__ import annotations

import hashlib
import io
import os
import re
import zipfile
from dataclasses import dataclass, field
from typing import List, Sequence, Tuple

from core.config import LIMITS
from core.security import strip_control_chars


class ValidationError(Exception):
    """Raised with a user-safe message."""


@dataclass(frozen=True)
class ValidatedFile:
    name: str
    ext: str
    sha256: str
    data: bytes = field(repr=False)


_EXT_RE = re.compile(r"^\.[a-z0-9]{1,8}$")


def clean_name(name: str) -> str:
    name = os.path.basename((name or "").replace("\\", "/"))
    return strip_control_chars(name).strip()[:100] or "unnamed"


_KANA_FULL = re.compile(r"[\u3040-\u30ff]")
_CJK_PLAIN = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]")
# The most common Chinese function characters (simplified and traditional forms). Correctly decoded Chinese contains
# them often (about one character in ten); text decoded with the wrong encoding almost never does.
_ZH_COMMON = frozenset("\u7684\u662f\u4e86\u5728\u548c\u6709\u4e3a\u4e2d\u4e0d\u8fd9\u4e00\u4eba\u4ee5\u4e0e\u5176\u5c06\u5bf9\u4e5f"
                       "\u70ba\u9019\u8207\u5c0d\u5c07\u4e86\u5011\u6211\u4f60\u4ed6")
_ZH_MIN_SHARE = 0.03


def _east_asian(data: bytes):
    """Older Chinese / Japanese text files (GBK, Shift-JIS, Big5) are not UTF-8. They decode without error as cp1252
    but become garbage, so when most bytes are non-ASCII try those encodings strictly and accept one only if the result
    really reads as that language: kana for Japanese, common function characters for Chinese. Returns text or None."""
    sample = data[:20000]
    if not sample or sum(b > 127 for b in sample) / len(sample) < 0.2:
        return None
    best, best_score = None, 0.0
    for enc in ("cp932", "gb18030", "big5"):
        try:
            text = data.decode(enc)
        except UnicodeError:
            continue
        chars = [c for c in text[:20000] if not c.isspace()]
        if not chars or len(_CJK_PLAIN.findall("".join(chars))) / len(chars) < 0.5:
            continue
        if enc == "cp932":
            kana = len(_KANA_FULL.findall("".join(chars))) / len(chars)
            if kana >= 0.1:
                return text                                    # Shift-JIS that really yields kana
            continue
        score = sum(c in _ZH_COMMON for c in chars) / len(chars)
        if score >= _ZH_MIN_SHARE and score > best_score:
            best, best_score = text, score
    return best


def decode_text(data: bytes) -> str:
    """Decode a TXT upload or raise ValidationError."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return data.decode("utf-16")
        except UnicodeError:
            raise ValidationError("The text file could not be decoded.")
    if b"\x00" in data:
        raise ValidationError("This looks like a binary file, not plain text.")
    try:
        return data.decode("utf-8-sig")
    except UnicodeError:
        pass
    asian = _east_asian(data)
    if asian is not None:
        return asian
    try:
        return data.decode("cp1252")
    except UnicodeError:
        raise ValidationError("The text file uses an unsupported encoding. Save it as UTF-8.")


def _check_pdf(data: bytes) -> None:
    if b"%PDF-" not in data[:1024]:
        raise ValidationError("This file is not a valid PDF (wrong file signature).")


def _check_docx(data: bytes) -> None:
    bio = io.BytesIO(data)
    if not zipfile.is_zipfile(bio):
        raise ValidationError("This file is not a valid DOCX document.")
    bad = "This DOCX file is invalid or unsafe to process."
    try:
        with zipfile.ZipFile(bio) as zf:
            infos = zf.infolist()
            if len(infos) > LIMITS.max_zip_entries:
                raise ValidationError(bad)
            names, declared = set(), 0
            for info in infos:
                parts = info.filename.split("/")
                if info.filename.startswith("/") or ".." in parts:
                    raise ValidationError(bad)
                declared += info.file_size
                if declared > LIMITS.max_docx_uncompressed_bytes:
                    raise ValidationError("This DOCX expands to an unsafe size.")
                if (info.compress_size and info.file_size > 1_000_000
                        and info.file_size / info.compress_size > LIMITS.max_zip_ratio):
                    raise ValidationError("This DOCX expands to an unsafe size.")
                names.add(info.filename)
            if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                raise ValidationError("This file is not a valid DOCX document.")
            if any(n.lower().endswith("vbaproject.bin") for n in names):
                raise ValidationError("Documents containing macros are not accepted.")
            # Headers can lie: verify the real decompressed size with a hard cap.
            actual = 0
            for info in infos:
                with zf.open(info) as fh:
                    while True:
                        chunk = fh.read(1 << 16)
                        if not chunk:
                            break
                        actual += len(chunk)
                        if actual > LIMITS.max_docx_uncompressed_bytes:
                            raise ValidationError("This DOCX expands to an unsafe size.")
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError):
        raise ValidationError(bad)


def validate_upload(name: str, data: bytes) -> ValidatedFile:
    display = clean_name(name)
    ext = os.path.splitext(display.lower())[1]
    if ext not in LIMITS.allowed_extensions:
        shown = ext if _EXT_RE.match(ext) else "this type"
        raise ValidationError(f"Unsupported file type ({shown}). Upload a PDF, DOCX or TXT file.")
    if not data:
        raise ValidationError("The file is empty.")
    if len(data) > LIMITS.max_file_bytes:
        raise ValidationError(f"The file is larger than {LIMITS.max_file_bytes // (1024 * 1024)} MB.")
    {".pdf": _check_pdf, ".docx": _check_docx, ".txt": decode_text}[ext](data)
    return ValidatedFile(display, ext, hashlib.sha256(data).hexdigest(), data)


def validate_batch(files: Sequence[Tuple[str, bytes]]) -> Tuple[List[ValidatedFile], List[str]]:
    """Validate several uploads. Returns (valid files, user-safe error strings)."""
    valid: List[ValidatedFile] = []
    errors: List[str] = []
    if len(files) > LIMITS.max_files:
        errors.append(f"Upload at most {LIMITS.max_files} files at a time. Extra files were ignored.")
        files = files[: LIMITS.max_files]
    seen = set()
    for name, data in files:
        try:
            v = validate_upload(name, data)
        except ValidationError as exc:
            errors.append(f"{clean_name(name)}: {exc}")
            continue
        if v.sha256 in seen:
            errors.append(f"{v.name}: duplicate of another uploaded file.")
            continue
        seen.add(v.sha256)
        valid.append(v)
    return valid, errors
