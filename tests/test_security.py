import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import logging
from core.security import RateLimiter, RedactingFilter, safe_filename, strip_control_chars


def test_rate_limiter_blocks_then_recovers():
    rl = RateLimiter(max_calls=2, period_seconds=10)
    assert rl.allow(now=0) and rl.allow(now=1)
    assert not rl.allow(now=2)
    assert rl.retry_after(now=2) > 0
    assert rl.allow(now=11)


def test_safe_filename_blocks_path_traversal():
    assert safe_filename("../../etc/passwd.pdf") == "passwd"
    assert safe_filename("my paper (final).pdf") == "my_paper_final"
    assert safe_filename("") == "paper"


def test_strip_control_chars():
    assert strip_control_chars("a\x00b\x07c\nd\te") == "abc\nd\te"


def test_logger_redacts_api_keys():
    rec = logging.LogRecord("x", logging.INFO, "", 0,
                            "key AIza" + "A" * 35 + " api_key=abc123", (), None)
    RedactingFilter().filter(rec)
    assert "AIza" not in rec.msg and "abc123" not in rec.msg


def test_safe_label_strips_markdown_syntax():
    from core.security import safe_label
    assert safe_label("![x](a.png) [y] <b>my paper</b>.txt") == "xa.png y bmy paperb.txt"
    assert safe_label("") == "paper" and len(safe_label("a" * 500)) <= 80


def test_badge_md_escapes_labels():
    import re
    from core.security import badge_md
    out = badge_md(["ResNet-50", "x] :red[boom", "![i](http://e)", "  "])
    assert out.count(":gray-badge[") == 3                       # blank label dropped
    for label in re.findall(r":gray-badge\[(.*?)(?<!\\)\]", out):
        assert not re.search(r"(?<!\\)[\[\]()<>]", label), label   # no live markup inside any badge
