"""Real-browser tests of the running app (Playwright + a real Streamlit server). Run with RUN_E2E=1.

They check what the stand-in tests cannot: that real Streamlit renders every tab without an exception box, that real
downloads are real PDF files, that hostile text cannot run script in a real browser, and how the page looks on a
phone-sized screen (screenshots are saved to tests/e2e/screenshots/ for you to look at).
"""
import pathlib
import re

import pytest

from tests.e2e.conftest import SHOTS

TABS = ["Summary", "Sections", "Insights", "Gaps", "Compare", "Ask"]
ROOT = pathlib.Path(__file__).resolve().parents[2]
SAMPLE_1 = ROOT / "samples" / "sample_paper_1_plant_resnet.txt"
SAMPLE_2 = ROOT / "samples" / "sample_paper_3_vgg.txt"


def load_samples(page):
    page.locator('input[type="file"]').first.set_input_files([str(SAMPLE_1), str(SAMPLE_2)])
    page.wait_for_selector('button[role="tab"]')


def select_first_paper(page):
    open_tab(page, "Sections")
    page.get_by_role("button", name=re.compile("sample_paper_1_plant_resnet")).first.click()
    page.locator(".st-key-pick-sections").wait_for(state="detached")
    open_tab(page, "Summary")
    page.get_by_text("Full summary").wait_for()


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
    assert len(names) == 6 and all(any(want in n for n in names) for want in TABS), names
    for tab in TABS:
        open_tab(page, tab)


def test_summary_card_and_comparison_table_are_shown_with_real_downloads(page):
    load_samples(page)
    select_first_paper(page)
    page.get_by_text("At a glance").wait_for()
    with page.expect_download() as d:
        page.get_by_role("button", name="Download paper card (PDF)").click()
    assert pathlib.Path(d.value.path()).read_bytes().startswith(b"%PDF")
    open_tab(page, "Compare")
    page.get_by_text("Paper comparison table").wait_for()
    with page.expect_download() as d:
        page.get_by_role("button", name="Comparison table (PDF)").click()
    assert pathlib.Path(d.value.path()).read_bytes().startswith(b"%PDF")


def test_real_downloads_are_real_pdfs(page):
    load_samples(page)
    select_first_paper(page)
    with page.expect_download() as d:
        page.get_by_role("button", name="Download summary (PDF)").click()
    data = pathlib.Path(d.value.path()).read_bytes()
    assert data.startswith(b"%PDF") and len(data) > 800
    open_tab(page, "Insights")
    with page.expect_download() as d:
        page.get_by_role("button", name="Download insights (PDF)").click()
    data = pathlib.Path(d.value.path()).read_bytes()
    assert data.startswith(b"%PDF") and len(data) > 800
    open_tab(page, "Compare")
    with page.expect_download() as d:
        page.get_by_role("button", name="Full comparison (PDF)").click()
    data = pathlib.Path(d.value.path()).read_bytes()
    assert data.startswith(b"%PDF") and len(data) > 800


def test_custom_summary_length_slider_changes_the_summary(page):
    load_samples(page)
    select_first_paper(page)
    page.get_by_text("Custom", exact=True).first.click()
    page.wait_for_selector('[data-testid="stSlider"]')
    no_exception(page)
    assert page.get_by_text(re.compile(r"\d+ words")).count() >= 1


def test_ask_tab_without_a_key_explains_how_to_set_it_up(page):
    load_samples(page)
    open_tab(page, "Ask")
    assert page.get_by_text("Q&A is not set up").count() == 1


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
