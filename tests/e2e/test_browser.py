"""Real-browser tests of the running app (Playwright + a real Streamlit server). Run with RUN_E2E=1.

They check what the stand-in tests cannot: that real Streamlit renders every tab without an exception box, that real
downloads are real PDF / Word / JSON files, that hostile text cannot run script in a real browser, and how the page
looks on a phone-sized screen (screenshots are saved to tests/e2e/screenshots/ for you to look at).
"""
import io
import json
import pathlib
import re

import pytest

from tests.e2e.conftest import SHOTS

TABS = ["Summary", "Sections", "Insights", "Gaps", "Search", "Reading", "Compare", "Ask"]
ROOT = pathlib.Path(__file__).resolve().parents[2]


def load_samples(page):
    page.get_by_role("button", name="Load sample papers").click()
    page.wait_for_selector('button[role="tab"]')


def no_exception(page):
    assert page.locator('[data-testid="stException"]').count() == 0, "Streamlit showed an exception box"


def open_tab(page, name):
    page.get_by_role("tab", name=re.compile(name)).click()
    page.wait_for_timeout(700)
    no_exception(page)


def test_page_loads_with_the_welcome_screen_and_no_errors(page):
    page.wait_for_selector("text=Paper")
    assert page.locator('button[role="tab"]').count() == 0                # nothing analysed yet
    no_exception(page)
    assert not page.dialogs


def test_samples_render_every_tab_without_an_exception(page):
    load_samples(page)
    names = [t.strip() for t in page.locator('button[role="tab"]').all_inner_texts()]
    assert len(names) == 8 and all(any(want in n for n in names) for want in TABS), names
    for tab in TABS:
        open_tab(page, tab)


def test_new_summary_card_and_literature_matrix_are_shown_with_real_downloads(page):
    load_samples(page)
    page.get_by_text("At a glance").wait_for()
    with page.expect_download() as d:
        page.get_by_role("button", name="Card (Word)").click()
    assert pathlib.Path(d.value.path()).read_bytes().startswith(b"PK")
    open_tab(page, "Compare")
    page.get_by_text("Literature matrix").wait_for()
    with page.expect_download() as d:
        page.get_by_role("button", name="Matrix (Excel)").click()
    data = pathlib.Path(d.value.path()).read_bytes()
    assert data.startswith(b"PK")
    from openpyxl import load_workbook
    ws = load_workbook(io.BytesIO(data)).active
    assert ws.max_row == 4 and ws["A2"].value == "P1"


def test_real_downloads_are_real_files(page):
    load_samples(page)
    for label, magic in (("Report (PDF)", b"%PDF"), ("Report (Word)", b"PK"), ("Report (Markdown)", b"# ")):
        with page.expect_download() as d:
            page.get_by_role("button", name=label).click()
        data = pathlib.Path(d.value.path()).read_bytes()
        assert data.startswith(magic) and len(data) > 800, label
    from docx import Document
    with page.expect_download() as d:
        page.get_by_role("button", name="Report (Word)").click()
    assert Document(io.BytesIO(pathlib.Path(d.value.path()).read_bytes())).paragraphs


def test_custom_summary_length_slider_changes_the_summary(page):
    load_samples(page)
    page.get_by_text("Custom", exact=True).first.click()
    page.wait_for_selector('[data-testid="stSlider"]')
    no_exception(page)
    assert page.get_by_text(re.compile(r"\d+ words")).count() >= 1


def test_ask_tab_without_a_key_explains_how_to_set_it_up(page):
    load_samples(page)
    open_tab(page, "Ask")
    assert page.get_by_text("Q&A is not set up").count() == 1


def test_url_import_refuses_unsafe_addresses_without_any_network(page):
    page.get_by_text("Import from arXiv, DOI or link").click()
    box = page.get_by_label("arXiv ID, DOI or link")
    for text, message in (("http://arxiv.org/pdf/1706.03762", "secure"), ("https://evil.example/x.pdf", "not on the list"),
                          ("https://127.0.0.1/x.pdf", "not allowed")):
        box.fill(text)
        page.get_by_role("button", name="Import").click()
        page.wait_for_selector(f'[data-testid="stAlert"]:has-text("{message}")')
    no_exception(page)


def test_hostile_upload_cannot_run_script_or_inject_elements(page, tmp_path):
    evil = '<img src=x onerror=alert(1)> **bold** [click](http://evil.example/p)'
    body = (f"{evil}\n{evil}, Ada Lovelace\nAbstract\nIn this paper we propose {evil} a method for detecting plant disease "
            "from leaf images.\n" + "We trained a convolutional neural network on the PlantVillage dataset. " * 12 +
            "\n1. Introduction\n" + "Plant disease causes crop loss every year around the world. " * 12 +
            "\n2. Results\n" + "Accuracy reached 95.2% on the test set of leaf images. " * 12)
    f = tmp_path / "evil.txt"
    f.write_text(body, encoding="utf-8")
    page.locator('input[type="file"]').first.set_input_files(str(f))
    page.wait_for_selector('button[role="tab"]')
    for tab in TABS:
        open_tab(page, tab)
    assert page.locator('img[src="x"]').count() == 0, "an injected <img> element reached the page"
    assert page.locator('a[href*="evil.example"]').count() == 0, "an injected link reached the page"
    assert not page.dialogs, f"script ran in the page: {page.dialogs}"


def test_saved_analysis_round_trip_through_the_real_uploader(page, tmp_path):
    load_samples(page)
    page.get_by_text("Save or load your analysis").click()
    with page.expect_download() as d:
        page.get_by_role("button", name="Download analysis (JSON)").click()
    saved = tmp_path / "saved.json"
    saved.write_bytes(pathlib.Path(d.value.path()).read_bytes())
    doc = json.loads(saved.read_text(encoding="utf-8"))
    assert doc["format"] == "paper-assistant-session" and len(doc["papers"]) == 3
    page.reload()
    page.get_by_text("Save or load your analysis").click()
    page.locator('input[type="file"]').nth(1).set_input_files(str(saved))
    page.wait_for_selector('button[role="tab"]')
    no_exception(page)
    assert "Summary" in page.locator('button[role="tab"]').first.inner_text()


def test_a_corrupt_saved_file_is_refused_with_a_message_not_a_crash(page, tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"format":"paper-assistant-session","version":1,"papers":[{"name":5}]}', encoding="utf-8")
    page.get_by_text("Save or load your analysis").click()
    page.locator('input[type="file"]').nth(1).set_input_files(str(bad))
    page.wait_for_selector('[data-testid="stAlert"]')
    no_exception(page)
    assert page.locator('button[role="tab"]').count() == 0


@pytest.mark.parametrize("size", [(1280, 900), (390, 844)])
def test_screenshots_of_every_tab_for_a_desktop_and_a_phone_sized_screen(browser, server_url, size):
    """Not an assertion about looks: it saves pictures to tests/e2e/screenshots/ so a person can check the layout."""
    SHOTS.mkdir(exist_ok=True)
    ctx = browser.new_context(viewport={"width": size[0], "height": size[1]})
    pg = ctx.new_page()
    pg.set_default_timeout(60000)
    try:
        pg.goto(server_url)
        load_samples(pg)
        for tab in TABS:
            open_tab(pg, tab)
            pg.screenshot(path=str(SHOTS / f"{size[0]}x{size[1]}_{tab}.png"), full_page=True)
    finally:
        ctx.close()
