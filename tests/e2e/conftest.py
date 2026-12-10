"""Fixtures for the real-browser tests. Nothing here runs unless RUN_E2E=1 (so the normal test run never needs a browser).

The server fixture starts the real app with `python -m streamlit run app.py` on a free port, with a clean environment:
no Gemini key (so the Ask tab shows its "not set up" state), no login mode, no history.
"""
import os
import pathlib
import socket
import subprocess
import sys
import time
import urllib.request

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SHOTS = pathlib.Path(__file__).resolve().parent / "screenshots"
E2E = os.environ.get("RUN_E2E") == "1"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_healthy(url: str, proc: subprocess.Popen, seconds: int = 90) -> None:
    end = time.time() + seconds
    while time.time() < end:
        if proc.poll() is not None:
            raise RuntimeError("streamlit exited early: " + (proc.stdout.read() or "")[-2000:])
        try:
            with urllib.request.urlopen(url + "/_stcore/health", timeout=2) as r:
                if r.read().strip() == b"ok":
                    return
        except OSError:
            time.sleep(0.5)
    raise RuntimeError("streamlit did not become healthy in time")


@pytest.fixture(scope="session")
def server_url():
    if not E2E:
        pytest.skip("set RUN_E2E=1 to run the real-browser tests")
    env = {k: v for k, v in os.environ.items()
           if k not in ("GEMINI_API_KEY", "AUTH_MODE", "PERSISTENT_HISTORY", "TRUSTED_PROXY_SECRET", "HISTORY_DB")}
    env["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless=true", f"--server.port={port}",
         "--server.address=127.0.0.1", "--browser.gatherUsageStats=false"],
        cwd=str(ROOT), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    url = f"http://127.0.0.1:{port}"
    try:
        _wait_healthy(url, proc)
        yield url
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


@pytest.fixture(scope="session")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api", reason="pip install -r requirements-e2e.txt")
    if not E2E:
        pytest.skip("set RUN_E2E=1 to run the real-browser tests")
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as exc:                       # browsers not downloaded yet
            pytest.skip("run: python -m playwright install chromium  (" + type(exc).__name__ + ")")
        yield b
        b.close()


@pytest.fixture()
def page(browser, server_url):
    ctx = browser.new_context(accept_downloads=True, viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    pg.set_default_timeout(60000)
    dialogs = []
    pg.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))     # an alert() from injected script would land here
    pg.dialogs = dialogs
    pg.goto(server_url)
    yield pg
    ctx.close()
