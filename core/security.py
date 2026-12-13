"""Shared security helpers: secrets, safe logging, rate limiting, text hygiene."""
from __future__ import annotations

import logging
import os
import re
import time
from collections import deque
from pathlib import Path
from typing import Deque, Optional


# ---------------------------------------------------------------- secrets
def env_file_path() -> Path:
    """The project's .env (always next to app.py, regardless of where you launch from)."""
    return Path(__file__).resolve().parents[1] / ".env"


def get_secret(name: str) -> Optional[str]:
    """Return a secret from the environment, then Streamlit secrets.

    Secrets are never hard-coded and never logged. Returns None if missing.
    """
    value = os.environ.get(name)
    if value and value.strip():
        return value.strip().strip("\"'")
    try:  # Streamlit secrets are optional (e.g. on Streamlit Cloud)
        import streamlit as st

        value = st.secrets.get(name)  # type: ignore[attr-defined]
        return str(value).strip().strip("\"'") if value else None
    except Exception:
        return None


def load_env() -> None:
    """Load the project's .env for local development.

    Fills variables that are missing OR empty (a plain load_dotenv would leave an empty
    GEMINI_API_KEY from the shell untouched). Tolerates a UTF-8 BOM.
    """
    try:
        from dotenv import dotenv_values
    except ImportError:
        return
    path = env_file_path()
    if not path.is_file():
        return
    for key, val in dotenv_values(path, encoding="utf-8-sig").items():
        if val and val.strip() and not os.environ.get(key):
            os.environ[key] = val.strip()


# ---------------------------------------------------------------- logging
_REDACT_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),            # Google API keys (AIza... format)
    re.compile(r"\bAQ\.[A-Za-z0-9_\-]{20,}"),         # Google API keys (newer AQ.... format)
    re.compile(r"(?i)(api[_-]?key|token|secret)\s*[=:]\s*\S+"),
]


class RedactingFilter(logging.Filter):
    """Strips anything that looks like a credential from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        for pattern in _REDACT_PATTERNS:
            message = pattern.sub("[REDACTED]", message)
        record.msg, record.args = message, ()
        return True


def get_logger(name: str = "paper_assistant") -> logging.Logger:
    """Logger that redacts secrets. Rule: never log paper content."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        handler.addFilter(RedactingFilter())
        logger.addHandler(handler)
        logger.setLevel(os.environ.get("LOG_LEVEL", "INFO").upper())
        logger.propagate = False
    return logger


# ---------------------------------------------------------------- rate limiting
class RateLimiter:
    """Sliding-window limiter. Keep one instance per user session."""

    def __init__(self, max_calls: int, period_seconds: int):
        self.max_calls = max_calls
        self.period = period_seconds
        self._calls: Deque[float] = deque()

    def _purge(self, now: float) -> None:
        while self._calls and now - self._calls[0] >= self.period:
            self._calls.popleft()

    def allow(self, now: Optional[float] = None) -> bool:
        now = time.monotonic() if now is None else now
        self._purge(now)
        if len(self._calls) >= self.max_calls:
            return False
        self._calls.append(now)
        return True

    def retry_after(self, now: Optional[float] = None) -> int:
        now = time.monotonic() if now is None else now
        self._purge(now)
        if len(self._calls) < self.max_calls:
            return 0
        return max(1, int(self.period - (now - self._calls[0])) + 1)


# ---------------------------------------------------------------- text hygiene
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def strip_control_chars(text: str) -> str:
    """Remove null bytes and control characters, keep newlines and tabs."""
    return _CONTROL_CHARS.sub("", text)


def safe_filename(name: str, default: str = "paper") -> str:
    """Reduce a user-supplied filename to a safe download name."""
    name = os.path.basename(name or "")
    stem = os.path.splitext(name)[0]
    stem = re.sub(r"[^A-Za-z0-9_\-]+", "_", stem).strip("_")[:60]
    return stem or default


# ---------------------------------------------------------------- output safety
_ASCII_PUNCT = re.compile(r"([!-/:-@\[-`{-~])")
# GFM autolink literals match on AST text nodes *after* CommonMark strips backslashes,
# so a zero-width space is needed to keep bare URLs/emails unclickable in Streamlit.
_AUTOLINK = re.compile(r"(?i)(https?(?=://)|www(?=\.)|(?:mailto|xmpp)(?=:)|@)")


def escape_markdown(text: str, strip: bool = True) -> str:
    """Make untrusted text render literally in st.markdown / st.error etc.

    Streamlit renders Markdown, which can load remote images (![](http://...)),
    create links, LaTeX ($..$), emoji shortcodes and :color[...] directives.
    Backslash-escaping every ASCII punctuation mark disables markup, and inserting
    a zero-width space inside URL/email triggers blocks GFM autolinks.
    """
    text = strip_control_chars(text or "")
    text = re.sub(r"\s*\n\s*", " ", text)
    if strip:
        text = text.strip()
    text = _AUTOLINK.sub("\\1\u200b", text)
    return _ASCII_PUNCT.sub(r"\\\1", text)


def md_highlight(parts) -> str:
    """Markdown for [(text, is_match), ...] with matches in bold. Every part is escaped,
    so the only markup in the result is the bold we add ourselves."""
    return "".join(("**" + escape_markdown(t, strip=False) + "**") if hit else escape_markdown(t, strip=False)
                   for t, hit in parts).strip()


_MD_EXPORT = re.compile(r"([\\`<>\[\]!*_|#])")


def md_safe(text: str) -> str:
    """Neutralise links, images, HTML and formatting in text written into an exported .md file."""
    text = re.sub(r"\s+", " ", strip_control_chars(text or "")).strip()
    return _MD_EXPORT.sub(r"\\\1", text)


def safe_label(name: str, limit: int = 80) -> str:
    """Plain label for widgets that may interpret Markdown (select boxes, etc.)."""
    return re.sub(r"[^\w .\-]", "", strip_control_chars(name or ""))[:limit].strip() or "paper"


def badge_md(items, color: str = "gray") -> str:
    """Inline badges (":gray-badge[text]") for a list of untrusted strings; every label is escaped."""
    return " ".join(f":{color}-badge[{escape_markdown(str(i))}]" for i in items if str(i).strip())
