"""Save / load analysis: round trip, strict validation of hostile files, and the sidebar panel."""
import sys, pathlib, json, copy, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dataclasses import replace
from core import session_io as sio
from core.config import LIMITS
from core.custom_summary import ensure_summary
from core.export import build_paper_markdown, build_paper_report
from core.export_docx import build_paper_docx
from core.pipeline import analyze_document
from core.reading import build_reading_view
from core.session_io import SessionFileError, dumps, loads
from core.validators import validate_upload
from tests.sample_paper import SAMPLE
from tests.sample_papers import PAPER_B
from tests.test_ui_smoke import HOSTILE, _unescaped_markup
from tests.ui_stub import FakeUpload, installed, run_app

_A = lambda t, n: analyze_document(validate_upload(n, t.encode()))
A, B = _A(SAMPLE, "a.txt"), _A(PAPER_B, "b.txt")
GOOD = json.loads(dumps([A, B]))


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


def _mut(fn, papers=1):
    doc = copy.deepcopy(GOOD)
    fn(doc)
    if papers and isinstance(doc["papers"], list):
        doc["papers"] = doc["papers"][:papers]
    return json.dumps(doc).encode()


def rejects(data, needle=None):
    try:
        loads(data)
    except SessionFileError as e:
        assert needle is None or needle in str(e), str(e)
        return str(e)
    raise AssertionError("should have been rejected")


def test_round_trip_is_exact_for_every_field_and_exports_work_on_loaded_papers():
    back = loads(dumps([A, B]))
    assert back == [A, B] and isinstance(back[0].section_text[0], tuple) and isinstance(back[0].key_info.metric_values[0], tuple) if back[0].key_info.metric_values else True
    a = back[0]
    assert a.summaries.keys() == A.summaries.keys() and all(isinstance(k, int) for k in a.summaries)
    assert "Summary (about 250" in build_paper_markdown(a, 250) and build_paper_report(a, 250)[:4] == b"%PDF" and build_paper_docx(a, 250)[:2] == b"PK"
    assert ensure_summary(a, 90) and build_reading_view(a, a.summaries[250]).summary_found > 0     # sentences survived


def test_unicode_and_control_characters():
    odd = replace(A, name="\u8bba\u6587 \U0001F4C4.txt", insights=replace(A.insights, tldr="\u65e5\u672c\u8a9e \u00e9\u00e8 \U0001F600"))
    assert loads(dumps([odd]))[0].insights.tldr == "\u65e5\u672c\u8a9e \u00e9\u00e8 \U0001F600"
    ctl = json.loads(dumps([A]))
    ctl["papers"][0]["name"] = "a\x00b\x07.txt"
    assert loads(json.dumps(ctl).encode())[0].name == "ab.txt"
    assert loads(b"\xef\xbb\xbf" + dumps([A])) [0] == A                                   # a BOM is tolerated


def test_not_a_saved_analysis_at_all():
    import pickle
    for data, needle in ((b"", "empty"), (b"not json", "not valid JSON"), (pickle.dumps({"a": 1}), "not valid JSON"),
                         (b"\xff\xfe\x00bad", "not valid JSON"), (b"[1,2,3]", "not a Paper Assistant"), (b'"text"', "not a Paper Assistant"),
                         (b"123", "not a Paper Assistant"), (b"null", "not a Paper Assistant"), (b"{}", "not a Paper Assistant"),
                         (b'{"format":"other","version":1,"papers":[]}', "not a Paper Assistant")):
        rejects(data, needle)
    rejects(_mut(lambda d: d.update(version=2)), "incompatible")
    rejects(_mut(lambda d: d.update(extra=1)), "only known fields")
    rejects(_mut(lambda d: d.update(papers=[])), "between 1 and")
    rejects(_mut(lambda d: d.update(papers={})), "between 1 and")
    rejects(json.dumps({**GOOD, "papers": [GOOD["papers"][0]] * (LIMITS.max_files + 1)}).encode(), "between 1 and")
    rejects(json.dumps({**GOOD, "papers": [GOOD["papers"][0]] * 2}).encode(), "same paper twice")


def test_every_kind_of_wrong_type_is_a_clean_rejection():
    def set_(path, value):
        def f(d):
            node = d["papers"][0]
            for k in path[:-1]:
                node = node[k]
            node[path[-1]] = value
        return f
    bad = [(["name"], 5), (["name"], None), (["name"], "x" * 500), (["pages"], "5"), (["pages"], True), (["pages"], 10 ** 7),
           (["truncated"], "yes"), (["truncated"], 1), (["word_count"], 3.5), (["word_count"], -1), (["word_count"], True),
           (["summaries"], []), (["summaries"], {"abc": "x"}), (["summaries"], {"250": 5}), (["summaries"], {"0": "x"}),
           (["summaries"], {"99999": "x"}), (["summaries"], {"-5": "x"}), (["sections_found"], "abstract"), (["sections_found"], ["nope"]),
           (["section_summaries"], {"nope": "x"}), (["insights", "section_words"], {"nope": 3}), (["insights", "reading_ease"], "high"),
           (["insights", "reading_ease"], 1e999), (["insights", "keywords"], [["a"]]), (["insights", "keywords"], [["a", "b"]]),
           (["key_info", "year"], 2023.5), (["key_info", "authors"], "A. B."), (["key_info", "authors"], [1]),
           (["key_info", "metric_values"], [["a"]]), (["key_info", "metric_values"], [["a", "b", "c"]]), (["key_info"], []),
           (["key_info"], {"title": "x", "bogus": 1}), (["gaps"], None), (["gaps", "limitations"], [None]),
           (["body_text"], 5), (["text"], "x" * (LIMITS.max_extracted_chars + 20_000)), (["text"], None),
           (["sha256"], "xyz"), (["sha256"], "A" * 64), (["sha256"], "0" * 63), (["sha256"], 5),
           (["sentences"], [{"text": "x", "extra": 1}]), (["sentences"], ["plain string"]), (["sentences"], [{"text": 5, "section": "x"}]),
           (["section_text"], [["a"]]), (["section_text"], [["a", "b", "c"]]), (["section_text"], "x"),
           (["references"], {"count": "5"}), (["quality"], [{"key": "k"}]), (["gap_hints"], [{"key": 1, "text": "t", "evidence": "e"}]),
           (["contributions"], [{"text": "t"}]), (["notes"], "note"), (["__class__"], "x"), (["$schema"], "x"), (["__proto__"], {})]
    for path, value in bad:
        rejects(_mut(set_(path, value)))
    for key in ("name", "sha256", "text", "key_info", "gaps", "insights", "summaries"):
        rejects(_mut(lambda d, k=key: d["papers"][0].pop(k)), "present")


def test_references_years_and_known_names_are_checked():
    d = copy.deepcopy(GOOD)
    d["papers"][0]["references"]["years"] = {"1": 1}
    rejects(json.dumps(d).encode())
    d["papers"][0]["references"]["years"] = {"x": 1}
    rejects(json.dumps(d).encode(), "whole-number keys")


def test_json_level_attacks():
    rejects(b'{"format":"paper-assistant-session","version":1,"papers":[NaN]}', "not valid JSON")
    rejects(b'{"format":"paper-assistant-session","version":1,"papers":[Infinity]}', "not valid JSON")
    rejects(b"[" * 200000, "not valid JSON")
    rejects(b'{"a":' * 100000, "not valid JSON")
    rejects(b'{"format":"paper-assistant-session","version":1,"papers":[{"pages":' + b"9" * 6000 + b"}]}")
    t = time.time()
    rejects(b'{"format":"x","version":1,"papers":[' + b"[" * 50000 + b"]" * 50000 + b"]}")
    assert time.time() - t < 5


def test_size_node_and_list_limits():
    data = dumps([A])
    with patched(sio, LIMITS=replace(LIMITS, session_max_bytes=1000)):
        rejects(data, "larger than")
    with patched(sio, LIMITS=replace(LIMITS, session_max_nodes=20)):
        rejects(data, "too much data")
    with patched(sio, LIMITS=replace(LIMITS, session_max_list=3)):
        rejects(data)
    big = json.loads(dumps([A]))
    big["papers"][0]["sentences"] = [{"text": "x", "section": "body"}] * (LIMITS.session_max_list + 1)
    rejects(json.dumps(big).encode())
    assert loads(dumps([A]))[0] == A


def test_nothing_in_the_loader_can_execute_code():
    import ast
    tree = ast.parse(pathlib.Path(sio.__file__).read_text(encoding="utf-8"))
    imported = {n.names[0].name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import)} | \
               {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert not imported & {"pickle", "marshal", "yaml", "subprocess", "os", "importlib", "shelve", "dill", "ctypes"}, imported
    called = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert not called & {"eval", "exec", "compile", "__import__", "open", "getattr", "setattr"}, called


# ------------------------------------------------------------------ the sidebar panel
def _state_with(**kw):
    def setup(st):
        for k, v in kw.items():
            setattr(st.session_state, k, v)
    return setup


def test_ui_download_button_appears_with_papers_and_its_data_loads_back():
    with installed() as st:
        st.session_state.want_samples = True
        assert run_app(ROOT, st) is None
        data = [k["data"] for a, k in st.called("download_button") if a[0] == "Download analysis (JSON)"][0]
        names = sorted(p.name for p in loads(data))
        assert names == sorted(a.name for a in st.session_state.analyses.values()) and len(names) == 3
    with installed() as st:
        assert run_app(ROOT, st) == "stop"
        assert not [1 for a, k in st.called("download_button") if a[0] == "Download analysis (JSON)"]        # nothing to save yet


def test_ui_loading_a_saved_file_restores_the_papers_and_every_tab_renders():
    with installed() as st:
        st.uploads_by_label["Load a saved analysis"] = FakeUpload("saved.json", dumps([A, B]))
        assert run_app(ROOT, st) is None
        assert set(st.session_state.analyses) == {A.sha256, B.sha256}
        assert any(a[0].startswith("Loaded 2 paper") for a, _ in st.called("toast"))
        assert len(st.called("tabs")[0][0][0]) == 8


def test_ui_bad_files_are_a_warning_and_load_nothing():
    for data in (b"not json", _mut(lambda d: d["papers"][0].update(sha256="bad")), _mut(lambda d: d["papers"][0].update(sections_found=["x"])),
                 b'{"format":"paper-assistant-session","version":1,"papers":[{"name":"<img src=x onerror=alert(1)>"}]}'):
        with installed() as st:
            st.uploads_by_label["Load a saved analysis"] = FakeUpload("saved.json", data)
            assert run_app(ROOT, st) == "stop" and not st.session_state.analyses
            warn = [a[0] for a, _ in st.called("warning")]
            assert warn and "<img" not in warn[0].replace("\\<", "") and "onerror=alert" not in warn[0] or "img" not in warn[0]


def test_ui_a_file_full_of_hostile_text_is_loaded_and_still_escaped_everywhere():
    hostile = _A(HOSTILE, "evil.txt")
    with installed() as st:
        st.uploads_by_label["Load a saved analysis"] = FakeUpload("saved.json", dumps([hostile]))
        assert run_app(ROOT, st) is None
        bad = [(m, t[:80]) for m, t in st.texts() if _unescaped_markup(t)]
        assert not bad, bad
        assert any("img src" in t for _, t in st.texts())


def test_ui_session_limit_and_duplicates():
    with installed() as st:
        st.session_state.analyses = {f"{i:064x}": replace(A, sha256=f"{i:064x}", name=f"p{i}.txt") for i in range(LIMITS.max_files)}
        st.uploads_by_label["Load a saved analysis"] = FakeUpload("saved.json", dumps([B]))
        assert run_app(ROOT, st) is None
        assert B.sha256 not in st.session_state.analyses and any("Session limit" in a[0] for a, _ in st.called("warning"))
    with installed() as st:
        st.session_state.analyses = {A.sha256: A}
        st.uploads_by_label["Load a saved analysis"] = FakeUpload("saved.json", dumps([A]))
        run_app(ROOT, st)
        assert len(st.session_state.analyses) == 1


def test_ui_the_same_file_is_not_loaded_twice_in_a_session():
    with installed() as st:
        st.uploads_by_label["Load a saved analysis"] = FakeUpload("saved.json", dumps([A]))
        run_app(ROOT, st)
        st.session_state.analyses.clear()
        run_app(ROOT, st)                                    # the uploader still holds the file on the next run
        assert not st.session_state.analyses
