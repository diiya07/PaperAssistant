"""Accessibility + consistency guards for both theme config files and the custom CSS palettes."""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tomllib

from ui.theme import DARK, LIGHT, build_css, light_only

DEFAULT = ROOT / ".streamlit" / "config.toml"
SYSTEM = ROOT / ".streamlit" / "config.system-theme.toml"


def _lum(h):
    h = h.lstrip("#")
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _ratio(a, b):
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _theme(path):
    return tomllib.loads(path.read_text(encoding="utf-8"))["theme"]


def _native(mode):
    """Streamlit colours for a mode: the default file is light-only, the system file has both."""
    return _theme(DEFAULT) if mode == "light" else _theme(SYSTEM)["dark"]


def test_default_config_is_light_only_and_system_config_has_both():
    assert light_only(DEFAULT) and _theme(DEFAULT)["base"] == "light"
    t = _theme(SYSTEM)
    assert "light" in t and "dark" in t and not light_only(SYSTEM)


def test_system_light_theme_matches_default_light_theme():
    d, s = _theme(DEFAULT), _theme(SYSTEM)["light"]
    for key in ("primaryColor", "backgroundColor", "secondaryBackgroundColor", "textColor", "borderColor"):
        assert d[key].lower() == s[key].lower(), key


def test_native_theme_text_is_readable_in_both_modes():
    for mode in ("light", "dark"):
        t = _native(mode)
        assert _ratio(t["textColor"], t["backgroundColor"]) >= 4.5, mode
        assert _ratio(t["textColor"], t["secondaryBackgroundColor"]) >= 4.5, mode
        assert _ratio(t["primaryColor"], t["backgroundColor"]) >= 4.5, mode       # tabs/links use it as text


def test_custom_element_palettes_are_readable():
    for name, pal in (("light", LIGHT), ("dark", DARK)):
        t = _native(name)
        bg, text = t["backgroundColor"], t["textColor"]
        for surface in (bg, pal["surface"], pal["soft"]):
            assert _ratio(pal["muted"], surface) >= 4.5, name
            assert _ratio(pal["accent"], surface) >= 4.5, name                    # accent used as text
        assert _ratio(text, pal["surface"]) >= 4.5, name
        assert _ratio(pal["button_ink"], pal["button_bg"]) >= 4.5, name           # button label
        assert _ratio(pal["button_bg"], bg) >= 3.0, name                          # button vs page (UI component)
        assert _ratio(pal["hero_ink"], pal["hero_from"]) >= 4.5 and _ratio(pal["hero_ink"], pal["hero_to"]) >= 4.5, name
        assert pal["accent"].lower() == t["primaryColor"].lower(), name           # one accent everywhere


def test_light_theme_is_actually_light():
    t = _theme(DEFAULT)
    assert _lum(t["backgroundColor"]) > 0.85 and _lum(LIGHT["surface"]) > 0.85     # near-white page and cards
    assert _lum(LIGHT["hero_from"]) > 0.6 and _lum(LIGHT["hero_to"]) > 0.5           # light hero banner, not dark


def test_css_follows_system_and_pins_explicit_theme():
    auto, dark, light = build_css(None), build_css("dark"), build_css("light")
    assert "prefers-color-scheme: dark" in auto and ":root:root" not in auto
    assert ":root:root{--pa-accent:#66A3BF" in dark and ":root:root{--pa-accent:#3368A0" in light
    assert "{user" not in auto and "{paper" not in auto                          # no interpolation points
