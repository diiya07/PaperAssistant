"""Per-user saved analyses on the server (SQLite). Off by default; for a deployed, logged-in setup only.

This is the one place where the app stores user data server-side, so it is deliberately small and strict:
  * Opt-in per save (the UI asks), never automatic. Entries are the same JSON as the "save analysis" file, which contains
    the FULL TEXT of the papers, so the UI says so and the user can delete entries or everything at any time.
  * Every query is parameterised and filtered by the user id from the verified login, so one user cannot read or delete
    another user's entries even by guessing an entry number.
  * Limits: entries per user, size per entry, total size per user. When full, saving is refused (nothing is silently
    deleted). Entries older than the retention period are removed.
  * Loading goes through the same strict validation as an uploaded file (core/session_io.py): the database content is
    treated as untrusted too.
  * secure_delete is on and the file is created readable by the owner only. Encrypt the disk or volume that holds it.
"""
from __future__ import annotations

import os
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable, List

from core.config import LIMITS
from core.pipeline import PaperAnalysis
from core.paper_name import paper_title
from core.security import get_secret, strip_control_chars
from core.session_io import SessionFileError, dumps, loads

_USER = re.compile(r"^[0-9a-f]{32}$")


class HistoryError(Exception):
    """Raised with a message that is safe to show."""


@dataclass(frozen=True)
class HistoryEntry:
    id: int
    created: str
    title: str
    papers: int
    size: int


def _now() -> datetime:
    return datetime.now(timezone.utc)


class HistoryStore:
    def __init__(self, path: str, clock: Callable[[], datetime] = _now):
        self.path, self._clock = str(path), clock
        parent = Path(self.path).resolve().parent
        parent.mkdir(parents=True, exist_ok=True)
        new = not Path(self.path).exists()
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL, created TEXT NOT NULL,
                title TEXT NOT NULL, papers INTEGER NOT NULL, size INTEGER NOT NULL, blob BLOB NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS entries_user ON entries(user_id)")
        if new:
            try:
                os.chmod(self.path, 0o600)                       # owner only (ignored on Windows)
            except OSError:
                pass

    def _db(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("PRAGMA secure_delete=ON")
        return _Tx(db)

    @staticmethod
    def _entry(entry_id) -> int:
        if isinstance(entry_id, bool) or not isinstance(entry_id, int) or entry_id < 1:
            raise HistoryError("That saved analysis was not found.")
        return entry_id

    @staticmethod
    def _check_user(user_id: str) -> None:
        if not isinstance(user_id, str) or not _USER.match(user_id):
            raise HistoryError("Not signed in.")

    def purge_expired(self) -> int:
        cutoff = (self._clock() - timedelta(days=LIMITS.history_retention_days)).isoformat()
        with self._db() as db:
            return db.execute("DELETE FROM entries WHERE created < ?", (cutoff,)).rowcount

    def save(self, user_id: str, analyses: Iterable[PaperAnalysis]) -> HistoryEntry:
        self._check_user(user_id)
        papers = list(analyses)
        if not papers:
            raise HistoryError("There is nothing to save.")
        blob = dumps(papers)
        if len(blob) > LIMITS.history_max_entry_bytes:
            raise HistoryError(f"This analysis is larger than {LIMITS.history_max_entry_bytes // (1024 * 1024)} MB.")
        title = re.sub(r"\s+", " ", strip_control_chars(paper_title(papers[0]))).strip()[:120]
        if len(papers) > 1:
            title = f"{title[:100]} (+{len(papers) - 1} more)"
        self.purge_expired()
        with self._db() as db:
            count, used = db.execute("SELECT COUNT(*), COALESCE(SUM(size), 0) FROM entries WHERE user_id = ?", (user_id,)).fetchone()
            if count >= LIMITS.history_max_entries:
                raise HistoryError(f"Your history is full ({LIMITS.history_max_entries} entries). Delete one first.")
            if used + len(blob) > LIMITS.history_max_user_bytes:
                raise HistoryError("Your history storage is full. Delete an entry first.")
            created = self._clock().isoformat()
            cur = db.execute("INSERT INTO entries (user_id, created, title, papers, size, blob) VALUES (?, ?, ?, ?, ?, ?)",
                             (user_id, created, title, len(papers), len(blob), blob))
            return HistoryEntry(cur.lastrowid, created, title, len(papers), len(blob))

    def list(self, user_id: str) -> List[HistoryEntry]:
        self._check_user(user_id)
        self.purge_expired()
        with self._db() as db:
            rows = db.execute("SELECT id, created, title, papers, size FROM entries WHERE user_id = ? ORDER BY id DESC",
                              (user_id,)).fetchall()
        return [HistoryEntry(*r) for r in rows]

    def load(self, user_id: str, entry_id: int) -> List[PaperAnalysis]:
        self._check_user(user_id)
        self.purge_expired()
        with self._db() as db:
            row = db.execute("SELECT blob FROM entries WHERE id = ? AND user_id = ?", (self._entry(entry_id), user_id)).fetchone()
        if row is None:
            raise HistoryError("That saved analysis was not found.")
        try:
            return loads(bytes(row[0]))
        except SessionFileError:
            raise HistoryError("That saved analysis could not be read.")

    def delete(self, user_id: str, entry_id: int) -> bool:
        self._check_user(user_id)
        with self._db() as db:
            return db.execute("DELETE FROM entries WHERE id = ? AND user_id = ?", (self._entry(entry_id), user_id)).rowcount > 0

    def delete_all(self, user_id: str) -> int:
        self._check_user(user_id)
        with self._db() as db:
            return db.execute("DELETE FROM entries WHERE user_id = ?", (user_id,)).rowcount


class _Tx:
    """sqlite3 connection as a context manager that commits on success, rolls back on error and always closes."""
    def __init__(self, db):
        self.db = db

    def __enter__(self):
        return self.db

    def __exit__(self, exc_type, exc, tb):
        try:
            self.db.commit() if exc_type is None else self.db.rollback()
        finally:
            self.db.close()
        return False


def store_from_env() -> HistoryStore:
    """The store at HISTORY_DB (default: data/history.sqlite3 next to the app). Mount a persistent, encrypted volume there."""
    path = (get_secret("HISTORY_DB") or str(Path(__file__).resolve().parents[1] / "data" / "history.sqlite3")).strip()
    return HistoryStore(path)
