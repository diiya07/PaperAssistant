"""Server-side saved analyses: isolation between users, limits, retention, tampering, and permissions."""
import sys, pathlib, os, sqlite3, tempfile, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from core import history_store as hs
from core.config import LIMITS
from core.history_store import HistoryError, HistoryStore, store_from_env
from core.pipeline import analyze_document
from core.session_io import dumps
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.sample_papers import PAPER_B

_A = lambda t, n: analyze_document(validate_upload(n, t.encode()))
A, B = _A(SAMPLE, "a.txt"), _A(PAPER_B, "b.txt")
U1, U2 = "1" * 32, "2" * 32
T0 = datetime(2026, 11, 1, 12, 0, tzinfo=timezone.utc)


class patched:
    def __init__(self, obj, **kw):
        self.obj, self.kw, self.old = obj, kw, {}

    def __enter__(self):
        for k, v in self.kw.items():
            self.old[k] = getattr(self.obj, k)
            setattr(self.obj, k, v)

    def __exit__(self, *a):
        for k, v in self.old.items():
            setattr(self.obj, k, v)


def store(clock=None):
    d = tempfile.mkdtemp()
    return HistoryStore(os.path.join(d, "sub", "h.sqlite3"), clock or (lambda: T0)) if clock else HistoryStore(os.path.join(d, "sub", "h.sqlite3"))


def err(fn, *a):
    try:
        fn(*a)
    except HistoryError as e:
        return str(e)
    raise AssertionError("expected HistoryError")


def test_save_list_load_round_trip_and_delete():
    s = store()
    e = s.save(U1, [A, B])
    assert e.papers == 2 and e.size > 1000 and e.title.endswith("(+1 more)") and e.id == 1
    assert [x.id for x in s.list(U1)] == [e.id]
    assert s.load(U1, e.id) == [A, B]
    assert s.delete(U1, e.id) is True and s.list(U1) == [] and s.delete(U1, e.id) is False
    assert "not found" in err(s.load, U1, e.id)


def test_users_cannot_see_load_or_delete_each_others_entries():
    s = store()
    e1, e2 = s.save(U1, [A]), s.save(U2, [B])
    assert [x.id for x in s.list(U1)] == [e1.id] and [x.id for x in s.list(U2)] == [e2.id]
    assert "not found" in err(s.load, U2, e1.id) and "not found" in err(s.load, U1, e2.id)       # guessing the id does not help
    assert s.delete(U2, e1.id) is False and len(s.list(U1)) == 1
    assert s.delete_all(U2) == 1 and len(s.list(U1)) == 1 and s.list(U2) == []


def test_user_ids_and_entry_ids_are_validated_against_injection():
    s = store()
    s.save(U1, [A])
    for bad in ("", "x", "1" * 31, "1" * 33, "G" * 32, "A" * 32, "1' OR '1'='1" + "0" * 20, "1" * 32 + "; DROP TABLE entries", None, 5, "../../etc"):
        for fn, args in ((s.list, ()), (s.save, ([A],)), (s.load, (1,)), (s.delete, (1,)), (s.delete_all, ())):
            assert "Not signed in" in err(fn, bad, *args), (bad, fn.__name__)
    for bad in ("1 OR 1=1", "1; DROP TABLE entries", 0, -1, 1.5, None, True, [1], "1"):
        assert "not found" in err(s.load, U1, bad) and "not found" in err(s.delete, U1, bad)
    assert len(s.list(U1)) == 1


def test_titles_are_cleaned_and_bounded():
    evil = replace(A, name="<img src=x>\x00\n" + "T" * 500 + ".txt")
    e = store().save(U1, [evil])
    assert len(e.title) <= 120 and "\x00" not in e.title and "\n" not in e.title and e.title.startswith("<img")   # plain text; the UI escapes it
    assert store().save(U1, [replace(A, key_info=replace(A.key_info, title=None))]).title == "a"   # the uploaded file name, no extension


def test_limits_refuse_instead_of_silently_deleting():
    s = store()
    assert "nothing to save" in err(s.save, U1, [])
    with patched(hs, LIMITS=replace(LIMITS, history_max_entries=2)):
        s.save(U1, [A])
        s.save(U1, [A])
        assert "history is full" in err(s.save, U1, [A]) and len(s.list(U1)) == 2
        assert s.save(U2, [A]).id                                                              # the limit is per user
    with patched(hs, LIMITS=replace(LIMITS, history_max_entry_bytes=1000)):
        assert "larger than" in err(store().save, U1, [A])
    s2 = store()
    with patched(hs, LIMITS=replace(LIMITS, history_max_user_bytes=40_000)):
        s2.save(U1, [A])
        assert "storage is full" in err(s2.save, U1, [A]) and len(s2.list(U1)) == 1


def test_entries_expire_after_the_retention_period():
    now = {"t": T0}
    s = store(lambda: now["t"])
    s.save(U1, [A])
    now["t"] = T0 + timedelta(days=LIMITS.history_retention_days - 1)
    assert len(s.list(U1)) == 1
    s.save(U1, [B])
    now["t"] = T0 + timedelta(days=LIMITS.history_retention_days + 1)
    assert [e.papers for e in s.list(U1)] == [1] and len(s.list(U1)) == 1                       # the first one is gone, the newer one stays
    assert s.purge_expired() == 0
    now["t"] = T0 + timedelta(days=LIMITS.history_retention_days * 3)
    assert s.list(U1) == [] and "not found" in err(s.load, U1, 1)


def test_database_content_is_treated_as_untrusted_when_loaded():
    s = store()
    e = s.save(U1, [A])
    good = json.loads(dumps([A]))
    for blob in (b"not json", b"{}", json.dumps({**good, "papers": [{**good["papers"][0], "sha256": "bad"}]}).encode(),
                 json.dumps({**good, "evil": 1}).encode(), b"\x80\x04pickle", b""):
        with sqlite3.connect(s.path) as db:
            db.execute("UPDATE entries SET blob = ? WHERE id = ?", (blob, e.id))
        assert "could not be read" in err(s.load, U1, e.id)


def test_file_is_owner_only_and_default_location_is_configurable():
    s = store()
    if os.name != "nt":
        assert oct(os.stat(s.path).st_mode & 0o777) == "0o600"
    d = tempfile.mkdtemp()
    old = os.environ.get("HISTORY_DB")
    try:
        os.environ["HISTORY_DB"] = os.path.join(d, "x", "mine.sqlite3")
        assert store_from_env().path == os.path.join(d, "x", "mine.sqlite3") and os.path.exists(os.path.join(d, "x", "mine.sqlite3"))
        os.environ.pop("HISTORY_DB")
        default = hs.get_secret("HISTORY_DB")
        assert default is None
    finally:
        os.environ.pop("HISTORY_DB", None) if old is None else os.environ.__setitem__("HISTORY_DB", old)
    assert "data/" in pathlib.Path(__file__).resolve().parents[1].joinpath(".gitignore").read_text(encoding="utf-8")


def test_two_stores_on_the_same_file_share_data_and_closing_is_clean():
    d = tempfile.mkdtemp()
    p = os.path.join(d, "h.sqlite3")
    HistoryStore(p).save(U1, [A])
    assert len(HistoryStore(p).list(U1)) == 1
    os.remove(p)                                              # no connection is left open, so the file can be removed (Windows)
    assert not os.path.exists(p)
