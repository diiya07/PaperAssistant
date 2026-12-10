"""The static rendering-safety rules from test_hardening.py, applied to every file under ui/ (including ui/tabs/)."""
import sys, pathlib, ast
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests.test_hardening import TEXT_CALLS, _safe

UI_FILES = sorted(p for p in (ROOT / "ui").rglob("*.py") if p.name != "__init__.py")


def test_ui_tabs_exist_and_are_scanned():
    names = {p.name for p in UI_FILES}
    assert {"summary.py", "sections.py", "insights.py", "gaps.py", "compare.py", "ask.py",
            "context.py", "common.py"} <= names


def test_unsafe_html_only_in_components_and_styles_across_all_of_ui():
    hits = {
        p.relative_to(ROOT).as_posix()
        for p in UI_FILES
        if any(
            k.arg == "unsafe_allow_html"
            for n in ast.walk(ast.parse(p.read_text(encoding="utf-8")))
            if isinstance(n, ast.Call)
            for k in n.keywords
        )
    }
    assert hits == {"ui/components.py", "ui/styles.py"}, hits


def test_every_text_call_in_ui_gets_literal_or_escaped_text():
    offenders = []
    for p in UI_FILES + [ROOT / "app.py"]:
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                    and n.func.value.id == "st" and n.func.attr in TEXT_CALLS and n.args):
                if any(k.arg == "unsafe_allow_html" for k in n.keywords):
                    continue
                if not _safe(n.args[0]):
                    offenders.append(f"{p.relative_to(ROOT)}:{n.lineno} st.{n.func.attr}")
    assert not offenders, offenders


def test_info_card_and_hero_only_get_static_text_anywhere_in_ui():
    def static(node):
        if isinstance(node, ast.Constant):
            return True
        if isinstance(node, ast.JoinedStr):
            return all(isinstance(v.value, ast.Attribute) and isinstance(v.value.value, ast.Name)
                       and v.value.value.id == "LIMITS" for v in node.values if isinstance(v, ast.FormattedValue))
        return False
    seen = 0
    for p in UI_FILES + [ROOT / "app.py"]:
        for c in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(c, ast.Call) and getattr(c.func, "id", "") in ("info_card", "hero"):
                seen += 1
                assert not c.keywords and all(static(a) for a in c.args), f"{p.name}:{c.lineno}"
    assert seen >= 4


def test_app_py_is_thin_wiring():
    assert len((ROOT / "app.py").read_text(encoding="utf-8").splitlines()) < 220
