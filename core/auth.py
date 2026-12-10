"""Who is using the app. ONLY for a deployed server, and never a hand-written login.

AUTH_MODE (setting):
  off    (default) nobody is identified. Local use. Nothing is stored on a server.
  oidc   Streamlit's built-in OpenID Connect login (st.login / st.user). The identity provider does the login; this app
         only reads the verified result. Needs Streamlit 1.42 or newer, Authlib and an [auth] section in secrets.toml.
  proxy  A reverse proxy in front of the app (oauth2-proxy, Authelia, Cloudflare Access, Caddy forward_auth, ...) does the
         login and passes the user's e-mail in a header. The header is trusted ONLY when the request also carries the
         shared secret in TRUSTED_PROXY_SECRET (at least 16 characters), because otherwise anyone who can reach the app
         directly could send a forged header. Without that secret the mode refuses to start (fail closed).

Anything wrong in the configuration raises AuthConfigError and the app stops with a clear message; it never falls back to
"everyone is allowed".
"""
from __future__ import annotations

import hashlib
import hmac
import re
from dataclasses import dataclass
from typing import Any, Mapping, Optional

from core.security import get_secret, strip_control_chars

MODES = ("off", "oidc", "proxy")
MIN_SECRET_CHARS = 16
SECRET_HEADER = "x-proxy-secret"
IDENTITY_HEADERS = ("x-auth-request-email", "x-forwarded-email", "x-forwarded-user")
_SUBJECT = re.compile(r"^[^\s\x00-\x1f\x7f]{1,254}$")
_EMAIL_OR_NAME = re.compile(r"^[^\s\x00-\x1f\x7f<>\"',;]{1,254}$")


class AuthConfigError(Exception):
    """The deployment is configured wrongly. The message is safe to show and says how to fix it."""


@dataclass(frozen=True)
class Identity:
    user_id: str          # stable, opaque (a hash); used as the storage key
    display: str          # what to show on screen (escape it first)
    method: str           # "oidc" or "proxy"


def auth_mode() -> str:
    mode = (get_secret("AUTH_MODE") or "off").strip().lower()
    if mode not in MODES:
        raise AuthConfigError("AUTH_MODE must be off, oidc or proxy.")
    return mode


def user_id_for(subject: str, issuer: str = "") -> str:
    """Opaque 32-character id. The same person always gets the same id; the e-mail is not stored as the key."""
    return hashlib.sha256(f"pa-user-v1|{issuer}|{subject.strip().lower()}".encode("utf-8")).hexdigest()[:32]


def _display(text: str) -> str:
    return re.sub(r"\s+", " ", strip_control_chars(text or "")).strip()[:80] or "signed-in user"


def from_oidc(user: Any) -> Optional[Identity]:
    """Identity from Streamlit's st.user. None unless the identity provider verified a login."""
    if user is None or getattr(user, "is_logged_in", False) is not True:
        return None
    subject = getattr(user, "sub", None) or getattr(user, "email", None)
    if not isinstance(subject, str) or not _SUBJECT.match(subject):
        return None
    issuer = getattr(user, "iss", "")
    name = getattr(user, "name", None) or getattr(user, "email", None) or ""
    return Identity(user_id_for(subject, issuer if isinstance(issuer, str) else ""), _display(str(name)), "oidc")


def from_proxy_headers(headers: Mapping[str, str], secret: Optional[str]) -> Optional[Identity]:
    """Identity from reverse-proxy headers, only when the shared secret matches (constant-time comparison)."""
    if not secret or len(secret) < MIN_SECRET_CHARS:
        raise AuthConfigError(f"AUTH_MODE=proxy needs TRUSTED_PROXY_SECRET with at least {MIN_SECRET_CHARS} characters.")
    h = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
    supplied = h.get(SECRET_HEADER, "")
    if not hmac.compare_digest(supplied.encode("utf-8"), secret.encode("utf-8")):
        return None
    for name in IDENTITY_HEADERS:
        value = h.get(name, "").strip()
        if value and _EMAIL_OR_NAME.match(value):
            return Identity(user_id_for(value), _display(value), "proxy")
    return None


def resolve_identity(mode: str, st_user: Any = None, headers: Optional[Mapping[str, str]] = None,
                     secret: Optional[str] = None) -> Optional[Identity]:
    """The identity for this request, or None when nobody is signed in. mode 'off' always gives None."""
    if mode == "oidc":
        return from_oidc(st_user)
    if mode == "proxy":
        return from_proxy_headers(headers or {}, secret)
    return None


def history_enabled(mode: str) -> bool:
    """Persistent history needs PERSISTENT_HISTORY=1 AND a login mode. Asking for it without a login is an error,
    because saving other people's papers without knowing whose they are would be unsafe."""
    wanted = (get_secret("PERSISTENT_HISTORY") or "").strip() == "1"
    if wanted and mode == "off":
        raise AuthConfigError("PERSISTENT_HISTORY=1 needs AUTH_MODE=oidc or AUTH_MODE=proxy.")
    return wanted
