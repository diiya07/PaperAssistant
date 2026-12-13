import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from core.config import LIMITS


def test_limits_sane():
    assert set(LIMITS.allowed_extensions) == {".pdf", ".docx", ".txt"}
    assert LIMITS.max_file_bytes <= 10 * 1024 * 1024
    assert LIMITS.summary_lengths == (100, 250, 500)
    assert 2 <= LIMITS.max_files <= 10
