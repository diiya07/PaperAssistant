"""A recording stand-in for Streamlit, so the UI code can be executed in tests without Streamlit installed.

This does NOT replace testing in a real browser: it checks that every tab renders without errors, which strings are
sent to Streamlit text calls, and that exports can be built. It cannot check layout, widget behaviour or styling.
"""
from __future__ import annotations

import contextlib
import runpy
import sys
import types
from typing import Any, Dict, List, Optional, Tuple

TEXT_METHODS = {"markdown", "caption", "subheader", "header", "title", "info", "warning", "error", "success",
                "write", "toast"}


class StopApp(Exception):
    pass


class RerunApp(Exception):
    pass


class State(dict):
    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError:
            raise AttributeError(k)

    def __setattr__(self, k, v):
        self[k] = v


class _Box:
    """Stands for containers, columns, tabs, expanders, forms, the sidebar and so on."""

    def __init__(self, st):
        self._st = st

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def __getattr__(self, name):
        return getattr(self._st, name)


class FakeStreamlit(types.ModuleType):
    def __init__(self):
        super().__init__("streamlit")
        self.calls: List[Tuple[str, tuple, dict]] = []
        self.components = types.SimpleNamespace(v1=types.SimpleNamespace(
            html=lambda *a, **k: self._rec("components_html", a, k)))
        self.session_state = State()
        self.uploads: Optional[list] = None
        self.uploads_by_label: Dict[str, list] = {}   # other uploaders (e.g. the saved-analysis box) by label
        self.text_inputs: Dict[str, str] = {}
        self.clicked: set = set()                 # button / form_submit_button labels that count as pressed
        self.secrets = types.SimpleNamespace(get=lambda *a, **k: None)
        self.sidebar = _Box(self)
        self.context = types.SimpleNamespace(headers={})            # st.context.headers (request headers)
        self.user = types.SimpleNamespace(is_logged_in=False)       # st.user (built-in OIDC login)

    # --- recording helpers
    def _rec(self, name, args, kwargs):
        self.calls.append((name, args, kwargs))

    def texts(self, include_html: bool = False) -> List[Tuple[str, str]]:
        """(method, text) for every call that renders text; HTML calls are excluded unless include_html."""
        out = []
        for name, args, kwargs in self.calls:
            if name in TEXT_METHODS and args and isinstance(args[0], str):
                if kwargs.get("unsafe_allow_html") and not include_html:
                    continue
                out.append((name, args[0]))
        return out

    def called(self, name: str) -> List[tuple]:
        return [(a, k) for n, a, k in self.calls if n == name]

    # --- widgets with real return values
    def columns(self, spec, **kw):
        self._rec("columns", (spec,), kw)
        return [_Box(self) for _ in range(spec if isinstance(spec, int) else len(spec))]

    def tabs(self, labels, **kw):
        self._rec("tabs", (labels,), kw)
        return [_Box(self) for _ in labels]

    def _choice(self, name, label, options, index=0, **kw):
        self._rec(name, (label, options), kw)
        key = kw.get("key")
        opts = list(options)
        if key in self.session_state:
            return self.session_state[key]
        val = opts[index] if opts and index is not None else None
        if key:
            self.session_state[key] = val
        return val

    def radio(self, label, options, index=0, **kw):
        return self._choice("radio", label, options, index, **kw)

    def dialog(self, title, **kw):
        """@st.dialog(...) decorator: the dialog body runs inline in tests."""
        return lambda fn: fn

    def selectbox(self, label, options, index=0, **kw):
        return self._choice("selectbox", label, options, index, **kw)

    def multiselect(self, label, options, default=None, **kw):
        self._rec("multiselect", (label, options), kw)
        key = kw.get("key")
        if key in self.session_state:
            return list(self.session_state[key])
        return list(default or [])

    def slider(self, label, min_value=0, max_value=100, value=None, **kw):
        self._rec("slider", (label, min_value, max_value), kw)
        key = kw.get("key")
        return self.session_state.get(key, value if value is not None else min_value)

    def checkbox(self, label, value=False, **kw):
        self._rec("checkbox", (label,), dict(kw, value=value))
        return bool(self.session_state.get(kw.get("key"), value))

    def text_input(self, label, value="", **kw):
        self._rec("text_input", (label,), kw)
        if label in self.text_inputs:
            return self.text_inputs[label]
        return self.session_state.get(kw.get("key"), value)

    def button(self, label, **kw):
        self._rec("button", (label,), kw)
        pressed = label in self.clicked or kw.get("key") in self.clicked
        if pressed and kw.get("on_click"):
            kw["on_click"](*(kw.get("args") or ()), **(kw.get("kwargs") or {}))
        return pressed

    def form_submit_button(self, label="Submit", **kw):
        self._rec("form_submit_button", (label,), kw)
        return label in self.clicked

    def download_button(self, label, data=None, **kw):
        self._rec("download_button", (label,), dict(kw, data=data))
        return False

    def file_uploader(self, label, **kw):
        self._rec("file_uploader", (label,), kw)
        if label in self.uploads_by_label:
            return self.uploads_by_label[label]
        return None if label == "Load a saved analysis" else self.uploads

    def stop(self):
        raise StopApp()

    def rerun(self):
        raise RerunApp()

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)

        def call(*args, **kwargs):
            self._rec(name, args, kwargs)
            if name in {"container", "expander", "form", "spinner", "chat_message", "empty", "popover"}:
                return _Box(self)
            return None
        return call


class FakeUpload:
    def __init__(self, name: str, data: bytes):
        self.name, self.size, self._data = name, len(data), data

    def getvalue(self) -> bytes:
        return self._data


@contextlib.contextmanager
def installed(st: Optional[FakeStreamlit] = None):
    """Temporarily make `import streamlit` return the stub, and drop UI modules that cached the real one."""
    st = st or FakeStreamlit()
    saved = {k: sys.modules.get(k) for k in ("streamlit",)}
    ui_mods = [m for m in sys.modules if m == "ui" or m.startswith("ui.")]
    saved_ui = {m: sys.modules.pop(m) for m in ui_mods if m != "ui"}
    sys.modules["streamlit"] = st
    try:
        yield st
    finally:
        for m in [m for m in sys.modules if m.startswith("ui.")]:
            sys.modules.pop(m, None)
        sys.modules.update(saved_ui)
        if saved["streamlit"] is None:
            sys.modules.pop("streamlit", None)
        else:
            sys.modules["streamlit"] = saved["streamlit"]


def run_app(root, st: FakeStreamlit) -> Optional[str]:
    """Execute app.py once against the stub. Returns 'stop' when the script ended with st.stop()."""
    try:
        runpy.run_path(str(root / "app.py"), run_name="__main__")
    except StopApp:
        return "stop"
    except RerunApp:
        return "rerun"
    return None
