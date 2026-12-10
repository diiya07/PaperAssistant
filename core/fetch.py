"""Import a paper PDF from an arXiv ID, a DOI or an allowlisted HTTPS URL.

This is a network input path, so every rule is enforced in code and tested (tests/test_fetch.py):
  * Allowlist: the host must be one of ALLOWED_HOSTS (exact match, no subdomain wildcards, no IP literals).
    An administrator can add hosts with FETCH_EXTRA_HOSTS (checked as plain DNS names).
  * HTTPS only, port 443 only, no user:password@ in the URL, ASCII host names only.
  * SSRF protection: the host name is resolved here, EVERY address must be a public one (no private, loopback,
    link-local, carrier-grade NAT, multicast, reserved or unspecified addresses, including IPv4-mapped IPv6), and the
    connection is then made to that checked address (pinned), so a second DNS answer cannot redirect it elsewhere.
  * Redirects are followed by hand, at most LIMITS.fetch_max_redirects times. A redirect must stay on the same host,
    or go from the DOI resolver (doi.org) to another allowlisted host, and the target is checked again from scratch.
  * No cookies are sent or stored, no credentials, GET only, no content decoding (so no decompression bombs).
  * Limits: total time, time per network operation, and bytes (same size as an upload). The body must look like a PDF.
  * Nothing is written to disk: the PDF is returned as bytes and goes through the normal upload validation.
"""
from __future__ import annotations

import http.client
import ipaddress
import json
import threading
import re
import socket
import ssl
import time
from dataclasses import dataclass
from typing import Any, Callable, Iterable, List, Optional, Tuple
from urllib.parse import quote, urljoin, urlsplit

from core.config import LIMITS
from core.security import RateLimiter, get_logger, get_secret

log = get_logger()

ALLOWED_HOSTS = frozenset({
    "arxiv.org", "export.arxiv.org", "doi.org", "dx.doi.org",
    "biorxiv.org", "www.biorxiv.org", "medrxiv.org", "www.medrxiv.org",
    "openreview.net", "aclanthology.org", "proceedings.mlr.press", "openaccess.thecvf.com",
    "europepmc.org", "pmc.ncbi.nlm.nih.gov", "www.ncbi.nlm.nih.gov", "hal.science", "zenodo.org",
})
DOI_HOSTS = frozenset({"doi.org", "dx.doi.org"})
API_HOSTS = frozenset({"api.crossref.org"})                  # metadata lookups (core/crossref.py); never used for PDFs
USER_AGENT = "PaperAssistant/1.0 (research paper import; contact: see project README)"
_CONTACT = re.compile(r"^[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]{1,200}\.[A-Za-z]{2,24}$")


def _user_agent() -> str:
    """With CONTACT_EMAIL set, Crossref's courtesy pool can reach the operator if the app misbehaves."""
    contact = (get_secret("CONTACT_EMAIL") or "").strip()
    return USER_AGENT if not _CONTACT.match(contact) else f"PaperAssistant/1.0 (mailto:{contact})"
_HOST_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9]([a-z0-9\-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}$")
_ARXIV_NEW = re.compile(r"^(?:arxiv:)?(\d{4}\.\d{4,5})(v\d{1,3})?$", re.I)
_ARXIV_OLD = re.compile(r"^(?:arxiv:)?([a-z\-]{2,20}(?:\.[A-Za-z]{2})?/\d{7})(v\d{1,3})?$", re.I)
_DOI = re.compile(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)?(10\.\d{4,9}/[-._;()/:A-Za-z0-9]{1,200})$", re.I)
_ARXIV_DOI = re.compile(r"^10\.48550/arxiv\.(.+)$", re.I)
_REDIRECT = {301, 302, 303, 307, 308}
_ARXIV_ABS = re.compile(r"^/abs/(\d{4}\.\d{4,5}(?:v\d{1,3})?|[a-z\-]+(?:\.[A-Za-z]{2})?/\d{7}(?:v\d{1,3})?)$", re.I)


_lock = threading.Lock()
_global_limiter = RateLimiter(LIMITS.fetch_global_per_hour, 3600)


class FetchError(Exception):
    """Raised with a message that is safe to show to the person."""


@dataclass(frozen=True)
class FetchedFile:
    name: str
    data: bytes
    url: str          # the final URL that served the file


# ------------------------------------------------------------------ what the person typed
def allowed_hosts() -> frozenset:
    extra = set()
    for raw in (get_secret("FETCH_EXTRA_HOSTS") or "").split(","):
        host = raw.strip().lower().rstrip(".")
        if host and _HOST_RE.match(host) and not _is_ip_literal(host):
            extra.add(host)
    return ALLOWED_HOSTS | extra


def _is_ip_literal(host: str) -> bool:
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def _normalise_host(host: Optional[str]) -> str:
    host = (host or "").lower().rstrip(".")
    if not host or not host.isascii() or not _HOST_RE.match(host) or _is_ip_literal(host):
        raise FetchError("That address is not allowed. Use an arXiv ID, a DOI or a link from a supported site.")
    return host


def check_url(url: str, hosts: Optional[frozenset] = None) -> Tuple[str, str]:
    """Validate one absolute URL against `hosts` (default: the PDF allowlist). Returns (host, path-with-query)."""
    if len(url) > LIMITS.fetch_max_source_chars * 2 or any(ord(c) < 33 or ord(c) == 127 for c in url) or "\\" in url:
        raise FetchError("That address is not valid.")
    parts = urlsplit(url)
    if parts.scheme.lower() != "https":
        raise FetchError("Only secure (https) links can be imported.")
    if parts.username is not None or parts.password is not None or "@" in parts.netloc:
        raise FetchError("Links with a user name or password are not allowed.")
    try:
        port = parts.port
    except ValueError:
        raise FetchError("That address is not valid.")
    if port not in (None, 443):
        raise FetchError("Only the standard secure port is allowed.")
    host = _normalise_host(parts.hostname)
    if host not in (hosts if hosts is not None else allowed_hosts()):
        raise FetchError("That site is not on the list of supported sites. Download the PDF and upload it instead.")
    path = parts.path or "/"
    return host, path + (("?" + parts.query) if parts.query else "")


def parse_source(text: str) -> Tuple[str, str]:
    """What the person typed -> (kind, url). kind is 'arxiv', 'doi' or 'url'."""
    s = (text or "").strip()
    if not s:
        raise FetchError("Enter an arXiv ID (like 1706.03762), a DOI or a link.")
    if len(s) > LIMITS.fetch_max_source_chars:
        raise FetchError("That is too long to be an arXiv ID, DOI or link.")
    if any(ord(c) < 32 or ord(c) == 127 for c in s) or re.search(r"\s", s):
        raise FetchError("That address is not valid.")
    m = _ARXIV_NEW.match(s) or _ARXIV_OLD.match(s)
    if m:
        return "arxiv", f"https://arxiv.org/pdf/{m.group(1)}{m.group(2) or ''}"
    m = _DOI.match(s)
    if m:
        doi = m.group(1)
        a = _ARXIV_DOI.match(doi)
        if a and (_ARXIV_NEW.match(a.group(1)) or _ARXIV_OLD.match(a.group(1))):
            return "arxiv", f"https://arxiv.org/pdf/{a.group(1)}"
        return "doi", "https://doi.org/" + quote(doi, safe="/:;()")
    if s.lower().startswith("http://"):
        raise FetchError("Only secure (https) links can be imported.")
    if "://" in s or s.lower().startswith(("www.", "arxiv.org", "doi.org")):
        url = s if "://" in s else "https://" + s
        host, path = check_url(url)
        m = _ARXIV_ABS.match(path)
        if host == "arxiv.org" and m:                       # an abstract page -> its PDF
            return "arxiv", f"https://arxiv.org/pdf/{m.group(1)}"
        return "url", url
    raise FetchError("That does not look like an arXiv ID, a DOI or a link.")


# ------------------------------------------------------------------ network safety
def is_public_ip(ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped                              # ::ffff:127.0.0.1 is loopback, not a public address
    return addr.is_global and not addr.is_multicast


def default_resolver(host: str) -> List[str]:
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError, OSError):
        raise FetchError("The site could not be found.")
    return [i[4][0] for i in infos]


def resolve_public(host: str, resolver: Callable[[str], Iterable[str]]) -> str:
    """The address to connect to. Every address the name resolves to must be public, otherwise the import stops."""
    addrs = [a for a in resolver(host)]
    if not addrs or not all(is_public_ip(a) for a in addrs):
        raise FetchError("That address is not allowed.")
    return addrs[0]


class _PinnedHTTPS(http.client.HTTPSConnection):
    """HTTPS connection that connects to an already checked IP address, but verifies the certificate for the host."""

    def __init__(self, host: str, ip: str, timeout: float):
        super().__init__(host, 443, timeout=timeout, context=ssl.create_default_context())
        self._ip = ip

    def connect(self) -> None:
        sock = socket.create_connection((self._ip, 443), timeout=self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


def default_connector(host: str, ip: str, timeout: float):
    return _PinnedHTTPS(host, ip, timeout)


# ------------------------------------------------------------------ the import
def _name_from(kind: str, url: str) -> str:
    path = urlsplit(url).path.rstrip("/")
    last = re.sub(r"[^A-Za-z0-9._\-]", "_", path.rsplit("/", 1)[-1])[:80] or "paper"
    if kind == "arxiv" or (urlsplit(url).hostname == "arxiv.org" and "/pdf/" in path):
        last = "arxiv_" + re.sub(r"[^A-Za-z0-9._\-]", "_", path.split("/pdf/", 1)[-1])[:60]
    return last if last.lower().endswith(".pdf") else last + ".pdf"


@dataclass(frozen=True)
class _Profile:
    """What one kind of download may do. PDFs and metadata answers share one hardened implementation (`_get`)."""
    name: str
    hosts: Callable[[], frozenset]
    accept: str
    max_bytes: Callable[[], int]
    seconds: Callable[[], int]
    follow_doi_redirects: bool
    type_ok: Callable[[str], bool]
    body_ok: Callable[[bytes], bool]
    wrong_type: str
    too_big: Callable[[], str]


_PDF = _Profile(
    "pdf", allowed_hosts, "application/pdf,*/*;q=0.1", lambda: LIMITS.fetch_max_bytes, lambda: LIMITS.fetch_seconds, True,
    lambda ct: not ct or "pdf" in ct or ct == "application/octet-stream", lambda b: b.startswith(b"%PDF"),
    "That link is a web page, not a PDF. Paste the direct PDF link or upload the file.",
    lambda: f"The file is larger than {LIMITS.fetch_max_bytes // (1024 * 1024)} MB.")
_JSON = _Profile(
    "json", lambda: API_HOSTS, "application/json", lambda: LIMITS.crossref_max_bytes, lambda: LIMITS.crossref_seconds, False,
    lambda ct: "json" in ct, lambda b: b.lstrip()[:1] == b"{",
    "The lookup service sent an unexpected answer.", lambda: "The lookup answer was too large.")


def _redirect_target(current_host: str, current_url: str, location: str, profile: _Profile = _PDF) -> str:
    target = urljoin(current_url, location)
    host, path = check_url(target, profile.hosts())          # https, port, allowlist, ASCII, no user info
    if host != current_host and not (profile.follow_doi_redirects and current_host in DOI_HOSTS):
        raise FetchError("The site tried to send the request to another site, which is not allowed.")
    m = _ARXIV_ABS.match(path)
    if profile.name == "pdf" and host == "arxiv.org" and m:  # a DOI that lands on an arXiv abstract page
        return f"https://arxiv.org/pdf/{m.group(1)}"
    return target


def _check_rates(session_limiter: Optional[RateLimiter]) -> None:
    with _lock:
        if session_limiter is not None and not session_limiter.allow():
            raise FetchError(f"Too many imports. Please wait about {session_limiter.retry_after()} seconds.")
        if not _global_limiter.allow():
            raise FetchError("Imports are busy right now. Please try again later.")


def _get(url: str, profile: _Profile, resolver, connector, clock, rate_check: Callable[[], None]) -> Tuple[bytes, str]:
    """GET `url` under every rule in the module docstring. Returns (body, final URL). Raises FetchError."""
    check_url(url, profile.hosts())
    rate_check()                                             # invalid input above does not use up the allowance
    started = clock()
    limit, budget = profile.max_bytes(), profile.seconds()
    for _hop in range(LIMITS.fetch_max_redirects + 1):
        host, path = check_url(url, profile.hosts())
        left = budget - (clock() - started)
        if left <= 0:
            raise FetchError("The download took too long.")
        ip = resolve_public(host, resolver)
        conn = connector(host, ip, min(LIMITS.fetch_socket_seconds, left))
        try:
            conn.request("GET", path, headers={"User-Agent": _user_agent(), "Accept": profile.accept,
                                               "Accept-Encoding": "identity", "Connection": "close"})
            resp = conn.getresponse()
            status = resp.status
            if status in _REDIRECT:
                location = resp.getheader("Location") or ""
                if not location:
                    raise FetchError("The site sent an invalid redirect.")
                url = _redirect_target(host, url, location, profile)
                continue
            if status != 200:
                raise FetchError(f"The site did not return the file (status {status}).")
            if (resp.getheader("Content-Encoding") or "identity").lower() != "identity":
                raise FetchError("The site sent compressed data, which is not accepted.")
            ctype = (resp.getheader("Content-Type") or "").split(";")[0].strip().lower()
            if not profile.type_ok(ctype):
                raise FetchError(profile.wrong_type)
            declared = resp.getheader("Content-Length")
            if declared and declared.isdigit() and int(declared) > limit:
                raise FetchError(profile.too_big())
            chunks, size = [], 0
            while True:
                if clock() - started > budget:
                    raise FetchError("The download took too long.")
                chunk = resp.read(64 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > limit:
                    raise FetchError(profile.too_big())
                chunks.append(chunk)
            data = b"".join(chunks)
            if not profile.body_ok(data):
                raise FetchError(profile.wrong_type)
            return data, url
        except FetchError:
            raise
        except (OSError, http.client.HTTPException, ssl.SSLError, TimeoutError) as exc:
            log.error("fetch failed: %s", type(exc).__name__)
            raise FetchError("The download failed. Check the address and your connection.")
        finally:
            try:
                conn.close()
            except Exception:
                pass
    raise FetchError("Too many redirects.")


def fetch_pdf(source: str, resolver: Callable[[str], Iterable[str]] = default_resolver,
              connector: Callable = default_connector, clock: Callable[[], float] = time.monotonic,
              session_limiter: Optional[RateLimiter] = None) -> FetchedFile:
    """Download the PDF named by `source`. Raises FetchError with a plain message on any problem."""
    kind, url = parse_source(source)
    data, final = _get(url, _PDF, resolver, connector, clock, lambda: _check_rates(session_limiter))
    return FetchedFile(_name_from(kind, final), data, final)


# ------------------------------------------------------------------ small JSON answers from allowlisted APIs
_global_json_limiter = RateLimiter(LIMITS.crossref_global_per_hour, 3600)


def _check_json_rates(session_limiter: Optional[RateLimiter]) -> None:
    with _lock:
        if session_limiter is not None and not session_limiter.allow():
            raise FetchError(f"Too many lookups. Please wait about {session_limiter.retry_after()} seconds.")
        if not _global_json_limiter.allow():
            raise FetchError("Lookups are busy right now. Please try again later.")


def _no_constants(name: str) -> None:
    raise ValueError("NaN and Infinity are not allowed")


def fetch_json(url: str, resolver: Callable[[str], Iterable[str]] = default_resolver,
               connector: Callable = default_connector, clock: Callable[[], float] = time.monotonic,
               session_limiter: Optional[RateLimiter] = None) -> Any:
    """GET a small JSON object from an allowlisted API host (api.crossref.org) with the same protections as PDF import.
    Returns the parsed object (never trusted: callers must validate it). Raises FetchError."""
    data, _ = _get(url, _JSON, resolver, connector, clock, lambda: _check_json_rates(session_limiter))
    try:
        doc = json.loads(data.decode("utf-8"), parse_constant=_no_constants)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise FetchError("The lookup service sent an answer that could not be read.")
    if not isinstance(doc, dict):
        raise FetchError("The lookup service sent an unexpected answer.")
    return doc
