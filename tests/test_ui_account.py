"""Login gate and history panel in the app (with the Streamlit stand-in)."""
import sys, pathlib, os, types, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.history_store import HistoryStore
from core.auth import user_id_for
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.ui_stub import FakeUpload, installed, run_app
from tests.test_auth import env, SECRET

SHA = validate_upload("p.txt", SAMPLE.encode()).sha256
PROXY_OK = {"X-Proxy-Secret": SECRET, "X-Auth-Request-Email": "ada@example.org"}


def run(setup=lambda st: None, upload=True, **environ):
    with env(**{"AUTH_MODE": None, "PERSISTENT_HISTORY": None, "TRUSTED_PROXY_SECRET": None, "HISTORY_DB": None, **environ}):
        with installed() as st:
            if upload:
                st.uploads = [FakeUpload("p.txt", SAMPLE.encode())]
            setup(st)
            return st, run_app(ROOT, st)


def errors(st):
    return " ".join(a[0] for a, _ in st.called("error")).replace("\\", "")


def test_default_mode_is_unchanged_no_login_and_no_history_panel():
    st, res = run()
    assert res is None and not st.called("login") and "Signed in as" not in " ".join(t for _, t in st.texts())
    assert not [1 for a, k in st.called("expander") if a and "saved analyses" in a[0]]


def test_bad_configuration_closes_the_app_with_a_clear_message():
    st, res = run(AUTH_MODE="sesame")
    assert res == "stop" and "AUTH_MODE must be" in errors(st) and not st.called("file_uploader")
    st, res = run(PERSISTENT_HISTORY="1")                                   # history without a login mode
    assert res == "stop" and "needs AUTH_MODE" in errors(st) and not st.called("file_uploader")
    st, res = run(AUTH_MODE="proxy")                                        # proxy mode without the shared secret
    assert res == "stop" and "TRUSTED_PROXY_SECRET" in errors(st) and not st.called("file_uploader")
    st, res = run(AUTH_MODE="proxy", TRUSTED_PROXY_SECRET="short")
    assert res == "stop" and "TRUSTED_PROXY_SECRET" in errors(st)


def test_oidc_not_signed_in_shows_only_a_sign_in_button():
    def clicked(st):
        st.clicked.add("Sign in")
    st, res = run(AUTH_MODE="oidc")
    assert res == "stop" and any("Please sign in" in a[0] for a, _ in st.called("info")) and not st.called("file_uploader")
    assert any(a[0] == "Sign in" for a, _ in st.called("button")) and not st.called("login")
    st, res = run(clicked, AUTH_MODE="oidc")
    assert st.called("login") and res == "stop"
    for bad in (types.SimpleNamespace(is_logged_in="true", sub="x"), types.SimpleNamespace(is_logged_in=False, sub="x"), types.SimpleNamespace()):
        st, res = run(lambda st, b=bad: setattr(st, "user", b), AUTH_MODE="oidc")
        assert res == "stop" and not st.called("file_uploader")


def test_oidc_signed_in_runs_the_app_and_shows_an_escaped_name_and_sign_out():
    who = types.SimpleNamespace(is_logged_in=True, sub="abc", name="Ada <img src=x onerror=alert(1)> [x](http://evil.example)", email="a@x.org")
    st, res = run(lambda st: setattr(st, "user", who), AUTH_MODE="oidc")
    assert res is None
    caps = [a[0] for a, _ in st.called("caption") if a[0].startswith("Signed in as")]
    assert caps and "<img" not in caps[0].replace("\\<", "") and "](http" not in caps[0].replace("\\]", "")
    assert any(a[0] == "Sign out" for a, _ in st.called("button"))
    st, res = run(lambda st: (setattr(st, "user", who), st.clicked.add("signout")), AUTH_MODE="oidc")
    assert st.called("logout")


def test_proxy_mode_denies_without_the_secret_and_admits_with_it():
    for headers in ({}, {"X-Auth-Request-Email": "ada@example.org"}, {**PROXY_OK, "X-Proxy-Secret": "wrong-wrong-wrong-wrong"},
                    {"X-Proxy-Secret": SECRET}):
        st, res = run(lambda st, h=headers: setattr(st.context, "headers", h), AUTH_MODE="proxy", TRUSTED_PROXY_SECRET=SECRET)
        assert res == "stop" and "Access denied" in errors(st) and not st.called("file_uploader"), headers
    st, res = run(lambda st: setattr(st.context, "headers", PROXY_OK), AUTH_MODE="proxy", TRUSTED_PROXY_SECRET=SECRET)
    assert res is None and any("Signed in as ada@example.org" in a[0].replace("\\", "") for a, _ in st.called("caption"))
    assert not any(a[0] == "Sign out" for a, _ in st.called("button"))                       # the proxy owns sign-out


def test_unexpected_errors_in_the_check_close_the_app_without_details():
    class Boom:
        @property
        def headers(self):
            raise RuntimeError("secret internal detail")
    st, res = run(lambda st: setattr(st, "context", Boom()), AUTH_MODE="proxy", TRUSTED_PROXY_SECRET=SECRET)
    assert res == "stop" and "closed" in errors(st) and "secret internal" not in errors(st)


# ------------------------------------------------------------------ history panel
def hist_env():
    d = tempfile.mkdtemp()
    return dict(AUTH_MODE="proxy", TRUSTED_PROXY_SECRET=SECRET, PERSISTENT_HISTORY="1", HISTORY_DB=os.path.join(d, "h.sqlite3"))


def as_user(email):
    return lambda st: setattr(st.context, "headers", {"X-Proxy-Secret": SECRET, "X-Auth-Request-Email": email})


def test_history_panel_save_requires_consent_and_lists_only_my_entries():
    e = hist_env()
    st, res = run(lambda st: as_user("ada@example.org")(st), **e)
    assert res is None
    ex = [a[0] for a, k in st.called("expander")]
    assert "My saved analyses" in ex
    save = [k for a, k in st.called("button") if k.get("key") == "hist_save"][0]
    assert save["disabled"] is True                                                         # no tick, no save
    st, res = run(lambda st: (as_user("ada@example.org")(st), st.session_state.update(hist_consent=True), st.clicked.add("hist_save")), **e)
    me, other = user_id_for("ada@example.org"), user_id_for("bob@example.org")
    store = HistoryStore(e["HISTORY_DB"])
    assert len(store.list(me)) == 1 and store.list(other) == []
    st, res = run(as_user("bob@example.org"), **e)                                           # another person sees nothing
    assert not [1 for a, k in st.called("button") if (k.get("key") or "").startswith("hist_load_")]
    st, res = run(as_user("ada@example.org"), **e)
    assert [1 for a, k in st.called("button") if (k.get("key") or "").startswith("hist_load_")]


def test_history_load_delete_and_delete_all():
    e = hist_env()
    me = user_id_for("ada@example.org")
    run(lambda st: (as_user("ada@example.org")(st), st.session_state.update(hist_consent=True), st.clicked.add("hist_save")), **e)
    entry = HistoryStore(e["HISTORY_DB"]).list(me)[0]
    st, res = run(lambda st: (as_user("ada@example.org")(st), st.clicked.add(f"hist_load_{entry.id}")), upload=False, **e)
    assert res is None and SHA in st.session_state.analyses                                   # loaded back into an empty session
    run(lambda st: (as_user("ada@example.org")(st), st.clicked.add(f"hist_del_{entry.id}")), **e)
    assert HistoryStore(e["HISTORY_DB"]).list(me) == []
    run(lambda st: (as_user("ada@example.org")(st), st.session_state.update(hist_consent=True), st.clicked.add("hist_save")), **e)
    run(lambda st: (as_user("ada@example.org")(st), st.session_state.update(hist_consent=True), st.clicked.add("hist_save")), **e)
    assert len(HistoryStore(e["HISTORY_DB"]).list(me)) == 2
    run(lambda st: (as_user("ada@example.org")(st), st.clicked.add("hist_delete_all")), **e)
    assert HistoryStore(e["HISTORY_DB"]).list(me) == []


def test_history_titles_are_escaped_and_a_broken_store_does_not_break_the_app():
    e = hist_env()
    me = user_id_for("ada@example.org")
    from core.pipeline import analyze_document
    from dataclasses import replace
    a = analyze_document(validate_upload("p.txt", SAMPLE.encode()))
    evil = replace(a, key_info=replace(a.key_info, title="<img src=x onerror=alert(1)> [x](http://evil.example)"))
    HistoryStore(e["HISTORY_DB"]).save(me, [evil])
    st, res = run(as_user("ada@example.org"), **e)
    shown = [a[0] for a, _ in st.called("caption") if "img" in a[0]]
    assert shown and not [t for t in shown if "<img" in t.replace("\\<", "") or "](http" in t.replace("\\]", "")]
    blocker = tempfile.NamedTemporaryFile(delete=False)               # a path below an existing FILE cannot be created on any OS
    blocker.close()
    bad = dict(e, HISTORY_DB=os.path.join(blocker.name, "sub", "h.sqlite3"))
    st, res = run(as_user("ada@example.org"), **bad)
    assert res is None and "not available" in errors(st)
