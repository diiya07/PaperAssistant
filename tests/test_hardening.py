"""Worst-case input, resource and secret-hygiene guards. These protect against regressions."""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ast, random, re, time
from core.config import LIMITS
from core.pipeline import analyze_document
from core.validators import validate_upload

random.seed(1)
VOCAB = ["neural", "network", "training", "model", "data", "image", "layer", "accuracy", "loss", "gradient",
         "feature", "learning", "sample", "result", "method"]


def _run(text: str, budget_s: float):
    t = time.time()
    analyze_document(validate_upload("x.txt", text[: LIMITS.max_extracted_chars].encode()))
    assert time.time() - t < budget_s, f"too slow: {time.time() - t:.1f}s"


def test_dense_similar_sentences_stay_fast():          # was 16 s / 2 GB with a graph library
    text = " ".join(" ".join(random.choice(VOCAB) for _ in range(14)).capitalize() + "."
                    for _ in range(LIMITS.max_extracted_chars // 105))
    _run(text, 8)


def test_pathological_text_patterns_stay_fast():
    n = LIMITS.max_extracted_chars
    for text in ("A. " * (n // 3), "Alpha Beta Gamma " * (n // 17), "a-\n" * (n // 3), "x" * n,
                 "The Big Data Set dataset " * (n // 25), "accuracy of 9 " * (n // 14),
                 "\n".join(f"{i}. Introduction" for i in range(n // 20))):
        _run(text, 8)


# ---------------------------------------------------------------- secret hygiene
def _repo_files(root=ROOT):
    skip = {".venv", "__pycache__", ".git", ".pytest_cache"}
    for p in root.rglob("*"):
        if p.is_file() and not (set(p.relative_to(root).parts) & skip) and p.stat().st_size < 2_000_000:
            yield p


_KEY = re.compile(r"AIza[0-9A-Za-z_\-]{35}|\bAQ\.[A-Za-z0-9_\-]{30,}")


def _files_with_keys(root=ROOT):
    """Paths of files that contain something shaped like an API key. Returns paths only, never the text found, so a
    failing test cannot print a secret. `.env` is skipped on purpose: it is the person's private, gitignored key file
    (test_env_is_gitignored checks that it can never be committed); `.env.example` and everything else are scanned."""
    found = []
    for p in _repo_files(root):
        if p.name == ".env":
            continue
        if p.suffix in {".py", ".md", ".toml", ".txt", ".example", ".sh", ".yml", ".yaml", ".json", ".cfg", ""} or p.name.startswith(".env"):
            if _KEY.search(p.read_text(encoding="utf-8", errors="ignore")):
                found.append(p)
    return found


def _leak_report(root=ROOT) -> str:
    """Empty when clean, otherwise a message naming the files (never the text found)."""
    leaked = [str(p.relative_to(root)) for p in _files_with_keys(root)]
    return f"possible API key in: {leaked}" if leaked else ""


def test_no_api_keys_committed():
    report = _leak_report()
    assert not report, report                                            # pytest prints the report string only
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert re.search(r"^GEMINI_API_KEY=\s*$", example, re.M)         # example file holds no key


def test_key_scanner_ignores_the_private_env_file_flags_other_files_and_never_prints_the_key():
    import tempfile
    fake = "AIza" + "B" * 35                                            # built at run time so this file holds no key-shaped text
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        (root / ".env").write_text(f"GEMINI_API_KEY={fake}\n", encoding="utf-8")                # allowed: private and gitignored
        (root / ".env.example").write_text(f"GEMINI_API_KEY={fake}\n", encoding="utf-8")        # a key in the example file is a leak
        (root / "notes.md").write_text(f"my key is {fake}", encoding="utf-8")
        (root / "clean.py").write_text("x = 1\n", encoding="utf-8")
        (root / "ci.yml").write_text(f"env: {fake}\n", encoding="utf-8")
        got = sorted(p.name for p in _files_with_keys(root))
        assert got == [".env.example", "ci.yml", "notes.md"], got
        report = _leak_report(root)
        assert ".env.example" in report and "notes.md" in report and fake not in report and "B" * 10 not in report


def test_env_is_gitignored():
    assert re.search(r"^\.env$", (ROOT / ".gitignore").read_text(encoding="utf-8"), re.M)


# ---------------------------------------------------------------- rendering safety (static)
def test_unsafe_html_only_in_two_audited_places():
    hits = []
    for p in list((ROOT / "ui").glob("*.py")) + [ROOT / "app.py"] + list((ROOT / "core").glob("*.py")):
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if "unsafe_allow_html=True" in line:
                hits.append(p.relative_to(ROOT).as_posix())
    assert sorted(set(hits)) == ["ui/components.py", "ui/styles.py"], hits


def test_info_card_is_only_called_with_static_text():
    tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
    def static(node):
        if isinstance(node, ast.Constant):
            return True
        if isinstance(node, ast.JoinedStr):         # f-strings may only interpolate LIMITS.<constant>
            return all(isinstance(v.value, ast.Attribute) and isinstance(v.value.value, ast.Name)
                       and v.value.value.id == "LIMITS" for v in node.values if isinstance(v, ast.FormattedValue))
        return False
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") in ("info_card", "hero")]
    assert calls
    for c in calls:
        assert not c.keywords and all(static(a) for a in c.args), f"dynamic HTML text at line {c.lineno}"
    assert all(not c.args for c in calls if c.func.id == "hero")


def test_streamlit_security_config():
    for name in ("config.toml", "config.system-theme.toml"):
        cfg = (ROOT / ".streamlit" / name).read_text(encoding="utf-8")
        assert "enableXsrfProtection = true" in cfg and 'showErrorDetails = "none"' in cfg, name
        assert 'address = "localhost"' in cfg, name                  # not exposed to the Wi-Fi network by default
        assert "gatherUsageStats = false" in cfg and re.search(r"maxUploadSize\s*=\s*\d+", cfg), name


TEXT_CALLS = {"subheader", "header", "title", "markdown", "caption", "info", "warning", "error", "success", "write"}
SAFE_FUNCS = {"escape_markdown", "_tick", "len", "safe_label", "md_highlight", "badge_md"}


def _safe(node) -> bool:
    """True if the expression can only produce developer-written text or escaped text."""
    if isinstance(node, ast.Constant):
        return True
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _safe(node.left) and _safe(node.right)
    if isinstance(node, ast.Call):
        return getattr(node.func, "id", "") in SAFE_FUNCS
    if isinstance(node, ast.JoinedStr):
        return all(isinstance(v, ast.Constant) or (isinstance(v, ast.FormattedValue) and _interp_ok(v.value))
                   for v in node.values)
    return False


NUMERIC_CONSTANTS = {"MAX_RESULTS", "MAX_QUERY_CHARS"}      # fixed numbers defined in our own code


def _interp_ok(e) -> bool:
    if _safe(e):
        return True
    if isinstance(e, ast.Name) and e.id in NUMERIC_CONSTANTS:
        return True
    if isinstance(e, ast.Attribute) and isinstance(e.value, ast.Name) and e.value.id == "LIMITS":
        return True
    return isinstance(e, ast.BinOp) and _interp_ok(e.left) and _interp_ok(e.right)


def test_every_text_call_gets_literal_or_escaped_text():
    """st.markdown/subheader/caption/... render Markdown, so untrusted text must be escaped first."""
    offenders = []
    for rel in ("app.py", "ui/components.py", "ui/views.py"):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                    and isinstance(n.func.value, ast.Name) and n.func.value.id == "st"
                    and n.func.attr in TEXT_CALLS and n.args):
                if any(k.arg == "unsafe_allow_html" for k in n.keywords):
                    continue                                   # audited separately (static-only test above)
                if not _safe(n.args[0]):
                    offenders.append(f"{rel}:{n.lineno} st.{n.func.attr}")
    assert not offenders, offenders
