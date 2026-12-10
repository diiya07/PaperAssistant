"""The stylesheet must keep its responsive and cross-browser guarantees (static checks; no browser needed)."""
from ui.theme import build_css

CSS = build_css(None)


def test_has_phone_tablet_and_wide_breakpoints():
    for bp in ("max-width: 1000px", "max-width: 900px", "max-width: 640px", "max-width: 400px", "min-width: 1800px"):
        assert bp in CSS


def test_touch_targets_and_ios_input_zoom():
    assert "(pointer: coarse)" in CSS and "min-height: 44px" in CSS and "font-size: 16px !important" in CSS


def test_safe_areas_and_no_viewport_height_traps():
    assert "env(safe-area-inset-left)" in CSS and "env(safe-area-inset-bottom)" in CSS
    assert "100vh" not in CSS                                    # 100vh is wrong on mobile browser bars
    assert "background-attachment: scroll" in CSS                # iOS Safari cannot do fixed backgrounds


def test_backdrop_filter_has_prefix_and_fallback():
    assert "-webkit-backdrop-filter" in CSS and "@supports not ((backdrop-filter" in CSS


def test_fonts_fall_back_to_system_fonts_on_every_os():
    for f in ("system-ui", "'Segoe UI'", "Roboto", "'Noto Sans'", "-apple-system"):
        assert f in CSS


def test_waterfall_is_lighter_on_phones_and_leaves_no_transform_behind():
    assert "pa-fall-lite" in CSS and "(pointer: coarse)" in CSS
    i = CSS.index("@keyframes pa-fall {")
    assert "transform: none; filter: none;" in CSS[i:i + 400]


def test_css_braces_balance():
    assert CSS.count("{") == CSS.count("}")
