"""Thumbs up / down on summaries and answers. Kept in the session only and downloadable as CSV.

Nothing is sent anywhere and nothing is written to disk by the app. An entry holds only: time, what was rated
("summary" or "answer"), the paper's file name, a short item id (like "summary:250" or "answer:3") and the rating.
It never holds paper text, questions or answers. The CSV is spreadsheet-formula safe (cells that start with = + - @ are
neutralised), because file names are untrusted text.
"""
from __future__ import annotations

import csv
import io
import re
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional, Tuple

from core.export import csv_safe

KINDS = ("summary", "answer")
RATINGS = ("up", "down")
MAX_ENTRIES = 500
_ITEM = re.compile(r"^(summary|answer):[A-Za-z0-9_\-]{1,40}$")
_SHA = re.compile(r"^[0-9a-f]{8,64}$")
HEADER = ["time_utc", "kind", "paper", "item", "rating"]


@dataclass(frozen=True)
class FeedbackEntry:
    time_utc: str
    kind: str
    paper: str
    item: str
    rating: str


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class FeedbackLog:
    def __init__(self, clock: Callable[[], str] = _now):
        self._clock = clock
        self._entries: "OrderedDict[Tuple[str, str, str], FeedbackEntry]" = OrderedDict()

    def __len__(self) -> int:
        return len(self._entries)

    def entries(self) -> List[FeedbackEntry]:
        return list(self._entries.values())

    def current(self, kind: str, paper_sha: str, item: str) -> Optional[str]:
        e = self._entries.get((kind, paper_sha, item))
        return e.rating if e else None

    def record(self, kind: str, paper_sha: str, paper_name: str, item: str, rating: str) -> Optional[str]:
        """Set a rating. Choosing the same rating again removes it. Returns the rating now stored (or None)."""
        if kind not in KINDS or rating not in RATINGS:
            raise ValueError("unknown feedback kind or rating")
        if not _ITEM.match(item) or not item.startswith(kind + ":") or not _SHA.match(paper_sha or ""):
            raise ValueError("invalid feedback item")
        key = (kind, paper_sha, item)
        if self._entries.get(key) and self._entries[key].rating == rating:
            del self._entries[key]
            return None
        self._entries.pop(key, None)
        name = re.sub(r"\s+", " ", paper_name or "").strip()[:120]
        self._entries[key] = FeedbackEntry(self._clock(), kind, name, item, rating)
        while len(self._entries) > MAX_ENTRIES:
            self._entries.popitem(last=False)                # forget the oldest
        return rating

    def counts(self) -> Dict[str, int]:
        return {r: sum(1 for e in self._entries.values() if e.rating == r) for r in RATINGS}

    def to_csv(self) -> str:
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\r\n")
        w.writerow(HEADER)
        for e in self._entries.values():
            w.writerow([csv_safe(e.time_utc), csv_safe(e.kind), csv_safe(e.paper), csv_safe(e.item), csv_safe(e.rating)])
        return buf.getvalue()
