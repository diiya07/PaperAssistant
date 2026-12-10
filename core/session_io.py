"""Save and load analysis results as a JSON file the person downloads and uploads again (opt-in).

The file is UNTRUSTED input when it is loaded: a person can edit it, or be handed one by someone else.
  * JSON only. Nothing is ever unpickled, evaluated or executed, and nothing in the file chooses what code runs.
  * The loader rebuilds the objects itself from the real dataclass field types: exact types, no unknown or missing
    fields, no booleans-as-numbers, no NaN or infinity, bounded string lengths, list lengths and total size.
  * Section names must be names the app knows (the UI looks them up), hashes must be 64 hex characters, numbers must be
    in sane ranges, and a file cannot hold more papers than the app allows.
  * Control characters are removed from every string. Everything shown from a loaded file still goes through the same
    escaping as freshly analysed text.
  * The file contains the FULL TEXT of the papers and the analysis, so the UI tells the person to keep it private.
"""
from __future__ import annotations

import dataclasses
import json
import math
import re
import typing
from datetime import date
from typing import Any, Dict, Iterable, List, Tuple

from core.config import LIMITS
from core.pipeline import PaperAnalysis
from core.section_summaries import DISPLAY_ORDER
from core.sections import SECTION_LABELS
from core.security import strip_control_chars

FORMAT = "paper-assistant-session"
VERSION = 1
_SHA = re.compile(r"^[0-9a-f]{64}$")
_INT_MIN, _INT_MAX = -10 ** 9, 10 ** 9
_BIG_TEXT_FIELDS = {"text", "body_text", "section_text"}      # paper text: up to the extraction limit
_KNOWN_SECTIONS = set(SECTION_LABELS) | set(DISPLAY_ORDER) | {"body", "other", "front", "references"}
_hints_cache: Dict[type, Dict[str, Any]] = {}


class SessionFileError(Exception):
    """Raised with a message that is safe to show. It never contains text from the file."""


# ------------------------------------------------------------------ writing
def dumps(analyses: Iterable[PaperAnalysis]) -> bytes:
    papers = [dataclasses.asdict(a) for a in analyses]
    doc = {"format": FORMAT, "version": VERSION, "created": date.today().isoformat(), "papers": papers}
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


# ------------------------------------------------------------------ reading
class _Budget:
    def __init__(self) -> None:
        self.nodes = 0

    def tick(self) -> None:
        self.nodes += 1
        if self.nodes > LIMITS.session_max_nodes:
            raise SessionFileError("The file holds too much data.")


def _hints(cls: type) -> Dict[str, Any]:
    if cls not in _hints_cache:
        _hints_cache[cls] = typing.get_type_hints(cls)
    return _hints_cache[cls]


def _bad(path: str, expected: str) -> SessionFileError:
    return SessionFileError(f"The file is not a valid saved analysis ({path}: expected {expected}).")


def _convert(v: Any, tp: Any, path: str, b: _Budget, big: bool = False) -> Any:
    b.tick()
    origin, args = typing.get_origin(tp), typing.get_args(tp)
    if origin is typing.Union:                                   # Optional[X]
        if v is None and type(None) in args:
            return None
        inner = [a for a in args if a is not type(None)]
        return _convert(v, inner[0], path, b, big)
    if tp is str:
        cap = LIMITS.max_extracted_chars + 10_000 if big else LIMITS.session_max_string
        if not isinstance(v, str) or len(v) > cap:
            raise _bad(path, "text of a reasonable length")
        return strip_control_chars(v)
    if tp is bool:
        if not isinstance(v, bool):
            raise _bad(path, "true or false")
        return v
    if tp is int:
        if isinstance(v, bool) or not isinstance(v, int) or not _INT_MIN <= v <= _INT_MAX:
            raise _bad(path, "a whole number")
        return v
    if tp is float:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > 1e9:
            raise _bad(path, "a number")
        return float(v)
    if origin in (list, typing.List):
        if not isinstance(v, list) or len(v) > LIMITS.session_max_list:
            raise _bad(path, "a list")
        return [_convert(x, args[0], f"{path}[{i}]", b, big) for i, x in enumerate(v)]
    if origin in (tuple, typing.Tuple):
        if not isinstance(v, list) or len(v) != len(args):
            raise _bad(path, f"a list of {len(args)} items")
        return tuple(_convert(x, a, f"{path}[{i}]", b, big) for i, (x, a) in enumerate(zip(v, args)))
    if origin in (dict, typing.Dict):
        if not isinstance(v, dict) or len(v) > LIMITS.session_max_list:
            raise _bad(path, "an object")
        out = {}
        for k, x in v.items():
            if args[0] is int:                                   # JSON object keys are always text
                if not isinstance(k, str) or not re.fullmatch(r"\d{1,9}", k):
                    raise _bad(path, "whole-number keys")
                key: Any = int(k)
            else:
                key = _convert(k, args[0], f"{path}.key", b)
            out[key] = _convert(x, args[1], f"{path}[{key}]", b, big)
        return out
    if dataclasses.is_dataclass(tp):
        if not isinstance(v, dict):
            raise _bad(path, "an object")
        hints, fields = _hints(tp), {f.name: f for f in dataclasses.fields(tp)}
        if set(v) - set(fields):
            raise _bad(path, "only known fields")
        kwargs = {}
        for name, f in fields.items():
            sub = f"{path}.{name}"
            if name in v:
                kwargs[name] = _convert(v[name], hints[name], sub, b, big or name in _BIG_TEXT_FIELDS)
            elif f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING:
                raise _bad(sub, "this field to be present")
        return tp(**kwargs)
    raise SessionFileError("The file is not a valid saved analysis.")


def _check_paper(a: PaperAnalysis, path: str) -> None:
    """Meaning checks that types alone cannot give. The UI relies on these (it looks names up in tables)."""
    if not _SHA.match(a.sha256):
        raise _bad(f"{path}.sha256", "64 hexadecimal characters")
    if not a.name.strip() or len(a.name) > 200:
        raise _bad(f"{path}.name", "a file name")
    if len(a.text) > LIMITS.max_extracted_chars or len(a.body_text) > LIMITS.max_extracted_chars:
        raise _bad(f"{path}.text", "text within the analysis limit")
    if a.pages is not None and not 0 <= a.pages <= 100_000:
        raise _bad(f"{path}.pages", "a page count")
    if not 0 <= a.word_count <= 10_000_000:
        raise _bad(f"{path}.word_count", "a word count")
    for label, names in (("sections_found", a.sections_found), ("insights.section_words", list(a.insights.section_words)),
                         ("section_summaries", list(a.section_summaries))):
        if any(n not in _KNOWN_SECTIONS for n in names):
            raise _bad(f"{path}.{label}", "known section names")
    if any(not 1 <= k <= 5000 for k in a.summaries):
        raise _bad(f"{path}.summaries", "summary lengths in words")
    if any(not 1500 <= y <= 2200 for y in a.references.years) if a.references else False:
        raise _bad(f"{path}.references.years", "years")


def loads(data: bytes) -> List[PaperAnalysis]:
    """Papers from a saved-analysis file. Raises SessionFileError (safe message) for anything wrong."""
    if not isinstance(data, (bytes, bytearray)) or not data:
        raise SessionFileError("The file is empty.")
    if len(data) > LIMITS.session_max_bytes:
        raise SessionFileError(f"The file is larger than {LIMITS.session_max_bytes // (1024 * 1024)} MB.")
    try:
        text = bytes(data).decode("utf-8-sig")
        doc = json.loads(text, parse_constant=_no_constants)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise SessionFileError("This is not a saved analysis file (it is not valid JSON).")
    if not isinstance(doc, dict) or doc.get("format") != FORMAT:
        raise SessionFileError("This is not a Paper Assistant saved analysis.")
    if doc.get("version") != VERSION:
        raise SessionFileError("This saved analysis was made by an incompatible version.")
    if set(doc) - {"format", "version", "created", "papers"}:
        raise _bad("file", "only known fields")
    papers = doc.get("papers")
    if not isinstance(papers, list) or not 1 <= len(papers) <= LIMITS.max_files:
        raise SessionFileError(f"The file must contain between 1 and {LIMITS.max_files} papers.")
    budget, out, seen = _Budget(), [], set()
    for i, raw in enumerate(papers):
        paper = _convert(raw, PaperAnalysis, f"papers[{i}]", budget)
        _check_paper(paper, f"papers[{i}]")
        if paper.sha256 in seen:
            raise SessionFileError("The file contains the same paper twice.")
        seen.add(paper.sha256)
        out.append(paper)
    return out


def _no_constants(name: str) -> None:
    raise ValueError("NaN and Infinity are not allowed")
