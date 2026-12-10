"""Accounts for a deployed server: identity from OIDC or a trusted proxy, fail-closed configuration."""
import sys, pathlib, os, types, ast
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from core import auth
from core.auth import (AuthConfigError, from_oidc, from_proxy_headers, history_enabled, resolve_identity, user_id_for)

SECRET = "s3cret-shared-value-123"


class env:
    def __init__(self, **kw):
        self.kw, self.old = kw, {}

    def __enter__(self):
        for k, v in self.kw.items():
            self.old[k] = os.environ.get(k)
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    def __exit__(self, *a):
        for k, v in self.old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def user(**kw):
    return types.SimpleNamespace(**{"is_logged_in": True, "sub": "abc123", "name": "Ada", "email": "ada@example.org", **kw})


def raises(fn, *a, **k):
    try:
        fn(*a, **k)
    except AuthConfigError as e:
        return str(e)
    raise AssertionError("expected AuthConfigError")


def test_mode_defaults_to_off_and_unknown_values_fail_closed():
    with env(AUTH_MODE=None):
        assert auth.auth_mode() == "off"
    for good in ("off", "oidc", "proxy", " OIDC ", "Proxy"):
        with env(AUTH_MODE=good):
            assert auth.auth_mode() == good.strip().lower()
    for bad in ("none", "basic", "true", "1", "oidc;off", "disabled"):
        with env(AUTH_MODE=bad):
            assert "AUTH_MODE must be" in raises(auth.auth_mode)


def test_user_ids_are_stable_opaque_and_case_insensitive():
    a = user_id_for("Ada@Example.org")
    assert a == user_id_for("ada@example.org ") and len(a) == 32 and all(c in "0123456789abcdef" for c in a)
    assert "ada" not in a and a != user_id_for("ada@example.org", "https://issuer.example") and a != user_id_for("bob@example.org")


def test_oidc_identity_only_for_a_verified_login():
    ident = from_oidc(user())
    assert ident and ident.method == "oidc" and ident.display == "Ada" and ident.user_id == user_id_for("abc123", "")
    assert from_oidc(None) is None and from_oidc(user(is_logged_in=False)) is None
    for not_true in ("true", 1, "yes", None, [True]):
        assert from_oidc(user(is_logged_in=not_true)) is None                      # must be exactly True
    assert from_oidc(types.SimpleNamespace()) is None and from_oidc(lambda: 1) is None
    assert from_oidc(user(sub=None)).user_id == user_id_for("ada@example.org")      # falls back to the e-mail
    for bad in ("", "has space", "tab\there", "x" * 300, "new\nline", None, 5):
        assert from_oidc(user(sub=bad, email=bad)) is None, bad
    assert from_oidc(user(iss="https://a.example")).user_id != from_oidc(user(iss="https://b.example")).user_id
    shown = from_oidc(user(name="A\x00da\n" + "x" * 200)).display
    assert "\x00" not in shown and "\n" not in shown and len(shown) <= 80


def test_proxy_requires_a_long_secret_or_refuses_to_run():
    for weak in (None, "", "short", "x" * 15):
        assert "TRUSTED_PROXY_SECRET" in raises(from_proxy_headers, {"X-Proxy-Secret": "x"}, weak)
    assert from_proxy_headers({}, SECRET) is None


def test_proxy_identity_needs_the_matching_secret_and_a_valid_header():
    h = {"X-Proxy-Secret": SECRET, "X-Auth-Request-Email": "ada@example.org"}
    ident = from_proxy_headers(h, SECRET)
    assert ident and ident.method == "proxy" and ident.user_id == user_id_for("ada@example.org") and ident.display == "ada@example.org"
    assert from_proxy_headers({k.lower(): v for k, v in h.items()}, SECRET) == ident               # header names are case-insensitive
    assert from_proxy_headers({k.upper(): v for k, v in h.items()}, SECRET) == ident
    for bad_secret in ("", "wrong", SECRET + "x", SECRET[:-1], SECRET.upper(), "\u00e9" * 20):
        assert from_proxy_headers({**h, "X-Proxy-Secret": bad_secret}, SECRET) is None, bad_secret
    assert from_proxy_headers({"X-Auth-Request-Email": "ada@example.org"}, SECRET) is None          # forged header, no secret
    assert from_proxy_headers({"X-Proxy-Secret": SECRET}, SECRET) is None                           # secret but nobody signed in
    assert from_proxy_headers({"X-Proxy-Secret": SECRET, "X-Forwarded-User": "ada"}, SECRET).display == "ada"
    first = from_proxy_headers({"X-Proxy-Secret": SECRET, "X-Forwarded-Email": "b@x.org", "X-Auth-Request-Email": "a@x.org"}, SECRET)
    assert first.display == "a@x.org"                                                              # fixed header priority


def test_proxy_header_values_are_validated():
    for bad in ("ada example", "a<b>@x.org", 'a"@x.org', "a,b@x.org", "x" * 300, "ada\nbob@x.org", "", "   ", "a;b"):
        assert from_proxy_headers({"X-Proxy-Secret": SECRET, "X-Auth-Request-Email": bad}, SECRET) is None, repr(bad)


def test_secret_comparison_is_constant_time():
    calls = []
    real = auth.hmac.compare_digest
    auth.hmac.compare_digest = lambda a, b: (calls.append(1), real(a, b))[1]
    try:
        from_proxy_headers({"X-Proxy-Secret": "nope", "X-Auth-Request-Email": "a@x.org"}, SECRET)
    finally:
        auth.hmac.compare_digest = real
    assert calls
    tree = ast.parse(pathlib.Path(auth.__file__).read_text(encoding="utf-8"))
    names = lambda n: {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Compare) and any(isinstance(o, (ast.Eq, ast.NotEq)) for o in n.ops)
                and names(n) & {"secret", "supplied"}]                                          # no ==/!= on the shared secret


def test_resolve_identity_dispatch_and_mode_off_never_identifies_anyone():
    h = {"X-Proxy-Secret": SECRET, "X-Auth-Request-Email": "ada@example.org"}
    assert resolve_identity("off", user(), h, SECRET) is None and resolve_identity("anything", user(), h, SECRET) is None
    assert resolve_identity("oidc", user(), h, SECRET).method == "oidc" and resolve_identity("oidc", None) is None
    assert resolve_identity("proxy", user(), h, SECRET).method == "proxy" and resolve_identity("proxy", user(), {}, SECRET) is None
    assert "TRUSTED_PROXY_SECRET" in raises(resolve_identity, "proxy", None, h, None)


def test_persistent_history_needs_the_flag_and_a_login_mode():
    with env(PERSISTENT_HISTORY=None):
        assert history_enabled("off") is False and history_enabled("oidc") is False
    for v in ("0", "true", "yes", "on", "", "2", "01"):
        with env(PERSISTENT_HISTORY=v):
            assert history_enabled("oidc") is False, v
    with env(PERSISTENT_HISTORY="1"):
        assert history_enabled("oidc") is True and history_enabled("proxy") is True
        assert "needs AUTH_MODE" in raises(history_enabled, "off")
