"""Import from arXiv / DOI / URL: every rule of the allowlist and SSRF protection, with a fake network."""
import sys, pathlib, http.client, ssl, socket
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from dataclasses import replace
from core import fetch
from core.config import LIMITS
from core.fetch import FetchError, check_url, fetch_pdf, is_public_ip, parse_source, resolve_public
from core.security import RateLimiter
from core.validators import validate_upload

PDF = b"%PDF-1.4\n" + b"1 0 obj << /Type /Catalog >> endobj\n" * 20 + b"%%EOF\n"
PUBLIC = lambda host: ["93.184.216.34"]


def setup_function(_=None):
    fetch._global_limiter = RateLimiter(LIMITS.fetch_global_per_hour, 3600)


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


class Resp:
    def __init__(self, status=200, headers=None, body=PDF, reads=None):
        self.status, self._h, self._body, self._pos, self.reads = status, {k.lower(): v for k, v in (headers or {}).items()}, body, 0, reads

    def getheader(self, name, default=None):
        return self._h.get(name.lower(), default)

    def read(self, n=-1):
        if self.reads is not None:
            self.reads.append(n)
        chunk = self._body[self._pos:self._pos + n]
        self._pos += len(chunk)
        return chunk


class Net:
    """Scripted fake network: {(host, path): Resp or callable}. Records every request."""
    def __init__(self, script):
        self.script, self.log, self.connects = script, [], []

    def connector(self, host, ip, timeout):
        self.connects.append((host, ip, timeout))
        net = self

        class Conn:
            def request(self, method, path, headers=None):
                net.log.append((host, method, path, dict(headers or {})))
                self.key = (host, path)

            def getresponse(self):
                r = net.script[self.key]
                return r() if callable(r) else r

            def close(self):
                pass
        return Conn()


def run(source, script, resolver=PUBLIC, **kw):
    net = Net(script)
    return net, fetch_pdf(source, resolver, net.connector, **kw)


def err(fn, *a, **k):
    try:
        fn(*a, **k)
    except FetchError as e:
        return str(e)
    raise AssertionError("expected FetchError")


# ------------------------------------------------------------------ what the person typed
def test_accepted_forms():
    cases = {"1706.03762": "https://arxiv.org/pdf/1706.03762", "arXiv:2005.14165v2": "https://arxiv.org/pdf/2005.14165v2",
             "hep-th/9901001": "https://arxiv.org/pdf/hep-th/9901001", "10.48550/arXiv.1706.03762": "https://arxiv.org/pdf/1706.03762",
             "https://arxiv.org/abs/1706.03762": "https://arxiv.org/pdf/1706.03762", "arxiv.org/abs/1706.03762v3": "https://arxiv.org/pdf/1706.03762v3",
             "10.1000/xyz-123": "https://doi.org/10.1000/xyz-123", "doi:10.1000/xyz": "https://doi.org/10.1000/xyz",
             "https://doi.org/10.1000/abc": "https://doi.org/10.1000/abc", "  1706.03762  ": "https://arxiv.org/pdf/1706.03762"}
    for text, url in cases.items():
        assert parse_source(text)[1] == url, text
    assert parse_source("https://aclanthology.org/P19-1001.pdf") == ("url", "https://aclanthology.org/P19-1001.pdf")
    assert parse_source("10.1000/abc")[0] == "doi" and parse_source("1706.03762")[0] == "arxiv"


def test_rejected_forms_each_rule():
    bad = {
        "http://arxiv.org/pdf/1706.03762": "secure",                # https only
        "https://evil.example/x.pdf": "not on the list",            # allowlist
        "https://arxiv.org.evil.example/x.pdf": "not on the list",  # look-alike suffix
        "https://evilarxiv.org/x.pdf": "not on the list",           # look-alike prefix
        "https://sub.arxiv.org/x.pdf": "not on the list",           # no wildcard subdomains
        "https://arxiv.org@evil.example/x.pdf": "user name",        # user info trick
        "https://user:pw@arxiv.org/x.pdf": "user name",
        "https://arxiv.org:8443/x.pdf": "port",                     # port
        "https://127.0.0.1/x.pdf": "not allowed",                   # IP literals
        "https://[::1]/x.pdf": "not allowed",
        "https://2130706433/x.pdf": "not allowed",
        "https://\u0430rxiv.org/x.pdf": "not allowed",              # Cyrillic a: homograph
        "https://arxiv.org/x y.pdf": "not valid",                   # whitespace
        "https://arxiv.org/a\\b.pdf": "not valid",                  # backslash
        "ftp://arxiv.org/x.pdf": "secure", "file:///etc/passwd": "secure", "javascript:alert(1)": "look like",
        "": "Enter", "   ": "Enter", "hello world": "not valid", "hello": "look like",
        "x" * 400: "too long", "1706.03762\n/etc/passwd": "not valid", "1706.03762\x00": "not valid",
    }
    for text, needle in bad.items():
        assert needle in err(parse_source, text), repr(text)[:50]


def test_extra_hosts_setting_is_validated():
    import os
    old = os.environ.get("FETCH_EXTRA_HOSTS")
    try:
        os.environ["FETCH_EXTRA_HOSTS"] = "papers.example.org, 10.0.0.1, localhost, bad host, EVIL.COM.,*.x.org"
        hosts = fetch.allowed_hosts()
        assert "papers.example.org" in hosts and "evil.com" in hosts
        assert not ({"10.0.0.1", "localhost", "bad host", "*.x.org"} & hosts)
        check_url("https://papers.example.org/a.pdf")
        os.environ.pop("FETCH_EXTRA_HOSTS")
        assert "not on the list" in err(check_url, "https://papers.example.org/a.pdf")
    finally:
        os.environ.pop("FETCH_EXTRA_HOSTS", None) if old is None else os.environ.__setitem__("FETCH_EXTRA_HOSTS", old)


# ------------------------------------------------------------------ SSRF protection
def test_is_public_ip_table():
    public = ["93.184.216.34", "8.8.8.8", "2606:2800:220:1:248:1893:25c8:1946"]
    private = ["127.0.0.1", "127.1.2.3", "10.0.0.5", "172.16.0.1", "172.31.255.255", "192.168.1.1", "169.254.169.254",
               "100.64.0.1", "0.0.0.0", "224.0.0.1", "240.0.0.1", "255.255.255.255", "::1", "::", "fe80::1", "fc00::1",
               "fd12:3456::1", "::ffff:127.0.0.1", "::ffff:10.0.0.1", "::ffff:169.254.169.254", "ff02::1", "192.0.2.1",
               "not an ip", "", "999.1.1.1"]
    assert all(is_public_ip(i) for i in public), [i for i in public if not is_public_ip(i)]
    assert not any(is_public_ip(i) for i in private), [i for i in private if is_public_ip(i)]


def test_resolve_public_requires_every_address_to_be_public():
    assert resolve_public("arxiv.org", lambda h: ["93.184.216.34", "8.8.8.8"]) == "93.184.216.34"
    for answer in (["127.0.0.1"], ["93.184.216.34", "10.0.0.1"], ["169.254.169.254"], ["::1"], [], ["::ffff:7f00:1"]):
        assert "not allowed" in err(resolve_public, "arxiv.org", lambda h, a=answer: a), answer


def test_a_private_address_stops_the_import_before_any_connection():
    net = Net({})
    for ip in ("127.0.0.1", "10.1.2.3", "169.254.169.254", "192.168.0.10"):
        assert "not allowed" in err(fetch_pdf, "1706.03762", lambda h, ip=ip: [ip], net.connector)
    assert net.connects == []


def test_connection_is_pinned_to_the_checked_address():
    answers = iter([["93.184.216.34"], ["10.0.0.9"]])          # a second lookup would return a private address
    net, got = run("1706.03762", {("arxiv.org", "/pdf/1706.03762"): Resp()}, resolver=lambda h: next(answers))
    assert net.connects[0][:2] == ("arxiv.org", "93.184.216.34") and got.data == PDF
    seen = {}

    def fake_connection(addr, timeout=None, **kw):
        seen["addr"] = addr
        raise OSError("blocked in test")
    with patched(fetch.socket, create_connection=fake_connection):
        c = fetch.default_connector("arxiv.org", "93.184.216.34", 5)
        try:
            c.connect()
        except OSError:
            pass
    assert seen["addr"] == ("93.184.216.34", 443) and c.host == "arxiv.org"
    assert c._context.check_hostname and c._context.verify_mode == ssl.CERT_REQUIRED       # certificate is verified


# ------------------------------------------------------------------ redirects
def test_same_host_redirects_and_doi_to_arxiv_are_followed():
    net, got = run("1706.03762", {("arxiv.org", "/pdf/1706.03762"): Resp(302, {"Location": "/pdf/1706.03762v7"}),
                                  ("arxiv.org", "/pdf/1706.03762v7"): Resp()})
    assert got.url.endswith("v7") and len(net.log) == 2
    net, got = run("10.48550/arXiv.1706.03762", {("arxiv.org", "/pdf/1706.03762"): Resp()})       # arXiv DOI skips doi.org
    assert [h for h, *_ in net.log] == ["arxiv.org"]
    net, got = run("10.1000/abc", {("doi.org", "/10.1000/abc"): Resp(302, {"Location": "https://arxiv.org/abs/1706.03762"}),
                                   ("arxiv.org", "/pdf/1706.03762"): Resp()})
    assert [h for h, *_ in net.log] == ["doi.org", "arxiv.org"] and got.name == "arxiv_1706.03762.pdf"


def test_redirects_to_other_hosts_schemes_and_addresses_are_refused():
    arx = ("arxiv.org", "/pdf/1706.03762")
    targets = {"https://evil.example/x.pdf": "not on the list", "http://arxiv.org/pdf/x": "secure",
               "https://127.0.0.1/x": "not allowed", "https://169.254.169.254/latest/meta-data/": "not allowed",
               "https://arxiv.org@evil.example/": "user name", "https://biorxiv.org/x.pdf": "another site",
               "https://arxiv.org:9999/x": "port", "//evil.example/x": "not on the list", "file:///etc/passwd": "secure"}
    for loc, needle in targets.items():
        net = Net({arx: Resp(302, {"Location": loc})})
        assert needle in err(fetch_pdf, "1706.03762", PUBLIC, net.connector), loc
        assert len(net.log) == 1                                   # the forbidden target was never requested


def test_redirect_to_an_allowed_host_that_resolves_privately_is_blocked_on_the_second_hop():
    net = Net({("doi.org", "/10.1000/abc"): Resp(302, {"Location": "https://arxiv.org/pdf/1706.03762"})})
    res = lambda h: ["93.184.216.34"] if h == "doi.org" else ["10.0.0.1"]
    assert "not allowed" in err(fetch_pdf, "10.1000/abc", res, net.connector) and len(net.connects) == 1


def test_redirect_loops_and_bad_redirects():
    loop = {("arxiv.org", "/pdf/1706.03762"): Resp(302, {"Location": "/pdf/1706.03762"})}
    net = Net(loop)
    assert "Too many redirects" in err(fetch_pdf, "1706.03762", PUBLIC, net.connector)
    assert len(net.log) == LIMITS.fetch_max_redirects + 1
    assert "invalid redirect" in err(fetch_pdf, "1706.03762", PUBLIC, Net({("arxiv.org", "/pdf/1706.03762"): Resp(302)}).connector)


# ------------------------------------------------------------------ what the response must look like
def test_request_is_a_plain_get_without_cookies_or_credentials():
    net, _ = run("1706.03762", {("arxiv.org", "/pdf/1706.03762"): Resp(302, {"Location": "/pdf/1706.03762v2", "Set-Cookie": "sid=secret; Path=/"}),
                                ("arxiv.org", "/pdf/1706.03762v2"): Resp(200, {"Set-Cookie": "x=y"})})
    for host, method, path, headers in net.log:
        assert method == "GET" and host == "arxiv.org"
        names = {k.lower() for k in headers}
        assert names == {"user-agent", "accept", "accept-encoding", "connection"}          # no Cookie, no Authorization
        assert headers["Accept-Encoding"] == "identity"
        assert "secret" not in str(headers)


def test_non_pdf_content_is_rejected():
    arx = ("arxiv.org", "/pdf/1706.03762")
    cases = [(Resp(200, {"Content-Type": "text/html"}, b"<html>hi</html>"), "web page"),
             (Resp(200, {"Content-Type": "application/pdf"}, b"<html>not a pdf</html>"), "web page"),
             (Resp(200, {}, b""), "web page"), (Resp(200, {"Content-Type": "application/json"}, b"{}"), "web page"),
             (Resp(200, {"Content-Encoding": "gzip"}, PDF), "compressed"), (Resp(404), "status 404"), (Resp(500), "status 500"),
             (Resp(403), "status 403")]
    for resp, needle in cases:
        assert needle in err(fetch_pdf, "1706.03762", PUBLIC, Net({arx: resp}).connector), needle
    ok = Resp(200, {"Content-Type": "application/octet-stream"})
    assert fetch_pdf("1706.03762", PUBLIC, Net({arx: ok}).connector).data == PDF
    ok = Resp(200, {"Content-Type": "application/pdf; charset=binary"})
    assert fetch_pdf("1706.03762", PUBLIC, Net({arx: ok}).connector).data == PDF


def test_size_limit_declared_and_streamed():
    arx = ("arxiv.org", "/pdf/1706.03762")
    with patched(fetch, LIMITS=replace(LIMITS, fetch_max_bytes=1000)):
        reads = []
        big_declared = Resp(200, {"Content-Length": "5000"}, PDF + b"0" * 5000, reads)
        assert "larger than" in err(fetch_pdf, "1706.03762", PUBLIC, Net({arx: big_declared}).connector)
        assert reads == []                                        # refused before reading anything
        reads = []
        liar = Resp(200, {"Content-Length": "10"}, PDF + b"0" * 900_000, reads)      # no or false Content-Length
        assert "larger than" in err(fetch_pdf, "1706.03762", PUBLIC, Net({arx: liar}).connector)
        assert len(reads) <= 3                                    # stopped early, did not download everything
        small = b"%PDF-1.4\n" + b"0" * 900
        assert fetch_pdf("1706.03762", PUBLIC, Net({arx: Resp(200, {}, small)}).connector).data == small


def test_time_limit_total_and_per_operation():
    arx = ("arxiv.org", "/pdf/1706.03762")
    t = {"now": 0.0}

    class SlowResp(Resp):
        def read(self, n=-1):
            t["now"] += 20
            return super().read(1000 if self._pos < len(self._body) else 0)
    with patched(fetch, LIMITS=replace(LIMITS, fetch_seconds=30)):
        e = err(fetch_pdf, "1706.03762", PUBLIC, Net({arx: SlowResp(200, {}, PDF * 20)}).connector, lambda: t["now"])
    assert "took too long" in e
    t["now"] = 0.0
    net = Net({arx: Resp(302, {"Location": "/pdf/1706.03762v2"}), ("arxiv.org", "/pdf/1706.03762v2"): Resp()})

    def jump():
        t["now"] += 29
        return t["now"]
    assert "took too long" in err(fetch_pdf, "1706.03762", PUBLIC, net.connector, jump)
    n2 = Net({arx: Resp()})
    fetch_pdf("1706.03762", PUBLIC, n2.connector)
    assert n2.connects[0][2] <= LIMITS.fetch_socket_seconds                   # per-operation timeout is passed to the socket


def test_network_failures_give_plain_messages_without_details():
    arx = ("arxiv.org", "/pdf/1706.03762")
    for exc in (OSError("C:\\secret\\path"), http.client.BadStatusLine("secret"), ssl.SSLError("secret cert"), TimeoutError("secret")):
        def boom(r=exc):
            raise r
        e = err(fetch_pdf, "1706.03762", PUBLIC, Net({arx: boom}).connector)
        assert "download failed" in e and "secret" not in e
    def no_dns(host):
        raise FetchError("The site could not be found.")
    assert "could not be found" in err(fetch_pdf, "1706.03762", no_dns, Net({}).connector)


def test_default_resolver_maps_dns_errors():
    with patched(fetch.socket, getaddrinfo=lambda *a, **k: (_ for _ in ()).throw(socket.gaierror("secret"))):
        assert "could not be found" in err(fetch.default_resolver, "arxiv.org")
    with patched(fetch.socket, getaddrinfo=lambda *a, **k: [(2, 1, 6, "", ("93.184.216.34", 443))]):
        assert fetch.default_resolver("arxiv.org") == ["93.184.216.34"]


def test_result_goes_through_normal_upload_validation_and_is_never_written_to_disk():
    import os, tempfile
    before = set(os.listdir(tempfile.gettempdir()))
    _, got = run("hep-th/9901001", {("arxiv.org", "/pdf/hep-th/9901001"): Resp()})
    assert got.name == "arxiv_hep-th_9901001.pdf" and validate_upload(got.name, got.data).ext == ".pdf"
    assert set(os.listdir(tempfile.gettempdir())) - before == set()
    _, got = run("https://aclanthology.org/P19-1001.pdf", {("aclanthology.org", "/P19-1001.pdf"): Resp()})
    assert got.name == "P19-1001.pdf"
    _, got = run("https://proceedings.mlr.press/v1/a;b?x=1", {("proceedings.mlr.press", "/v1/a;b?x=1"): Resp()})
    assert got.name.endswith(".pdf") and "/" not in got.name and ";" not in got.name and "?" not in got.name


def test_rate_limits_per_session_and_for_the_whole_server():
    ok = {("arxiv.org", "/pdf/1706.03762"): lambda: Resp()}          # a fresh response for every request
    lim = RateLimiter(2, 3600)
    for _ in range(2):
        fetch_pdf("1706.03762", PUBLIC, Net(ok).connector, session_limiter=lim)
    net = Net(ok)
    assert "Too many imports" in err(fetch_pdf, "1706.03762", PUBLIC, net.connector, session_limiter=lim) and net.connects == []
    fetch._global_limiter = RateLimiter(1, 3600)
    fetch_pdf("1706.03762", PUBLIC, Net(ok).connector)
    assert "busy" in err(fetch_pdf, "1706.03762", PUBLIC, Net(ok).connector)
    # invalid input does not use up the allowance
    lim2 = RateLimiter(1, 3600)
    for bad in ("", "http://arxiv.org/x", "https://evil.example/x"):
        err(fetch_pdf, bad, PUBLIC, Net(ok).connector, session_limiter=lim2)
    assert lim2.allow()
