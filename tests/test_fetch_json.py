"""JSON lookups through the same hardened download code as PDF import (used for Crossref)."""
import sys, pathlib, json, os
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from dataclasses import replace
from core import fetch
from core.config import LIMITS
from core.fetch import FetchError, check_url, fetch_json, parse_source
from core.security import RateLimiter
from tests.test_fetch import Net, PUBLIC, Resp, err, patched

URL = "https://api.crossref.org/works/10.1234%2Fabc"
GOOD = json.dumps({"message": {"title": ["T"]}}).encode()
HDR = {"Content-Type": "application/json; charset=UTF-8"}


def setup_function(_=None):
    fetch._global_limiter = RateLimiter(LIMITS.fetch_global_per_hour, 3600)
    fetch._global_json_limiter = RateLimiter(LIMITS.crossref_global_per_hour, 3600)


def ok(body=GOOD, headers=HDR, status=200):
    return {("api.crossref.org", "/works/10.1234%2Fabc"): lambda: Resp(status, headers, body)}


def get(script=None, **kw):
    net = Net(script or ok())
    return net, fetch_json(URL, PUBLIC, net.connector, **kw)


def test_json_answer_is_returned_parsed_with_a_plain_get_and_no_cookies():
    net, doc = get()
    assert doc == {"message": {"title": ["T"]}}
    host, method, path, headers = net.log[0]
    assert (host, method, path) == ("api.crossref.org", "GET", "/works/10.1234%2Fabc")
    assert {k.lower() for k in headers} == {"user-agent", "accept", "accept-encoding", "connection"} and headers["Accept"] == "application/json"
    assert net.connects[0][:2] == ("api.crossref.org", "93.184.216.34")


def test_contact_address_is_added_to_the_user_agent_only_when_valid():
    old = os.environ.get("CONTACT_EMAIL")
    try:
        os.environ["CONTACT_EMAIL"] = "ops@example.org"
        net, _ = get()
        assert net.log[0][3]["User-Agent"] == "PaperAssistant/1.0 (mailto:ops@example.org)"
        for bad in ("not an email", "a@b", "x@y.z\r\nX-Evil: 1", "a b@c.org", "<a@b.org>"):
            os.environ["CONTACT_EMAIL"] = bad
            net, _ = get()
            assert net.log[0][3]["User-Agent"] == fetch.USER_AGENT, bad
    finally:
        os.environ.pop("CONTACT_EMAIL", None) if old is None else os.environ.__setitem__("CONTACT_EMAIL", old)


def test_the_two_allowlists_are_separate():
    for host in ("arxiv.org", "doi.org", "evil.example", "crossref.org", "api.crossref.org.evil.example", "sub.api.crossref.org"):
        assert "not on the list" in err(check_url, f"https://{host}/works/x", fetch.API_HOSTS), host
    assert check_url("https://api.crossref.org/works/x", fetch.API_HOSTS)[0] == "api.crossref.org"
    assert "not on the list" in err(parse_source, "https://api.crossref.org/works/10.1234%2Fabc")       # never usable for PDF import
    for url in ("https://arxiv.org/pdf/1706.03762", "https://doi.org/10.1234/abc", "http://api.crossref.org/works/x",
                "https://api.crossref.org:8443/works/x", "https://user@api.crossref.org/works/x", "https://127.0.0.1/works/x"):
        assert err(fetch_json, url, PUBLIC, Net({}).connector)


def test_private_addresses_and_redirects_are_refused_like_for_pdfs():
    net = Net(ok())
    assert "not allowed" in err(fetch_json, URL, lambda h: ["10.0.0.1"], net.connector) and net.connects == []
    key = ("api.crossref.org", "/works/10.1234%2Fabc")
    for loc, needle in (("https://evil.example/x", "not on the list"), ("https://arxiv.org/abs/1706.03762", "not on the list"),
                        ("https://doi.org/10.1/x", "not on the list"), ("http://api.crossref.org/x", "secure"), ("https://127.0.0.1/x", "not allowed")):
        net = Net({key: Resp(302, {"Location": loc})})
        assert needle in err(fetch_json, URL, PUBLIC, net.connector), loc
        assert len(net.log) == 1
    net = Net({key: Resp(302, {"Location": "/works/other"}), ("api.crossref.org", "/works/other"): lambda: Resp(200, HDR, GOOD)})
    assert fetch_json(URL, PUBLIC, net.connector) == {"message": {"title": ["T"]}}                  # same host: followed
    loop = Net({key: Resp(302, {"Location": "/works/10.1234%2Fabc"})})
    assert "Too many redirects" in err(fetch_json, URL, PUBLIC, loop.connector)


def test_only_json_objects_are_accepted():
    cases = [(GOOD, {"Content-Type": "text/html"}, "unexpected answer"), (GOOD, {}, "unexpected answer"), (b"[1,2]", HDR, "unexpected answer"),
             (b'"text"', HDR, "unexpected answer"), (b"<html>", HDR, "unexpected answer"), (b"", HDR, "unexpected answer"),
             (b'{"a": NaN}', HDR, "could not be read"), (b'{"a": Infinity}', HDR, "could not be read"), (b'{"a": ', HDR, "could not be read"),
             (b'{"a":' * 100000 + b"1" + b"}" * 100000, HDR, "could not be read"), (b'{"a": "\xff\xfe"}', HDR, "could not be read"),
             (GOOD, {**HDR, "Content-Encoding": "gzip"}, "compressed")]
    for body, headers, needle in cases:
        assert needle in err(fetch_json, URL, PUBLIC, Net(ok(body, headers)).connector), (body[:20], headers)
    for status in (404, 429, 500):
        assert f"status {status}" in err(fetch_json, URL, PUBLIC, Net(ok(GOOD, HDR, status)).connector)


def test_size_and_time_limits_are_the_small_json_limits():
    with patched(fetch, LIMITS=replace(LIMITS, crossref_max_bytes=500)):
        reads = []
        big = {("api.crossref.org", "/works/10.1234%2Fabc"): lambda: Resp(200, {**HDR, "Content-Length": "9999"}, b"{" + b" " * 9998 + b"}", reads)}
        assert "too large" in err(fetch_json, URL, PUBLIC, Net(big).connector) and reads == []
        liar = {("api.crossref.org", "/works/10.1234%2Fabc"): lambda: Resp(200, HDR, b"{" + b" " * 500000 + b"}", reads)}
        assert "too large" in err(fetch_json, URL, PUBLIC, Net(liar).connector) and len(reads) <= 3
    t = {"now": 0.0}

    class Slow(Resp):
        def read(self, n=-1):
            t["now"] += 10
            return super().read(100 if self._pos < len(self._body) else 0)
    slow = {("api.crossref.org", "/works/10.1234%2Fabc"): lambda: Slow(200, HDR, b"{" + b" " * 5000 + b"}")}
    with patched(fetch, LIMITS=replace(LIMITS, crossref_seconds=15)):
        assert "took too long" in err(fetch_json, URL, PUBLIC, Net(slow).connector, lambda: t["now"])
    assert LIMITS.crossref_max_bytes < LIMITS.fetch_max_bytes and LIMITS.crossref_seconds < LIMITS.fetch_seconds


def test_lookup_limits_are_separate_from_pdf_import_limits():
    lim = RateLimiter(2, 3600)
    for _ in range(2):
        get(session_limiter=lim)
    net = Net(ok())
    assert "Too many lookups" in err(fetch_json, URL, PUBLIC, net.connector, session_limiter=lim) and net.connects == []
    fetch._global_json_limiter = RateLimiter(1, 3600)
    get()
    assert "Lookups are busy" in err(fetch_json, URL, PUBLIC, Net(ok()).connector)
    fetch._global_limiter = RateLimiter(1, 3600)                    # using up PDF imports does not block lookups, and vice versa
    fetch._global_json_limiter = RateLimiter(5, 3600)
    get()
    pdf = {("arxiv.org", "/pdf/1706.03762"): lambda: Resp()}
    fetch.fetch_pdf("1706.03762", PUBLIC, Net(pdf).connector)
    assert "busy" in err(fetch.fetch_pdf, "1706.03762", PUBLIC, Net(pdf).connector)
    get()


def test_pdf_import_behaviour_is_unchanged_by_the_shared_code():
    net = Net({("arxiv.org", "/pdf/1706.03762"): lambda: Resp()})
    assert fetch.fetch_pdf("1706.03762", PUBLIC, net.connector).name == "arxiv_1706.03762.pdf"
    assert net.log[0][3]["Accept"].startswith("application/pdf")
