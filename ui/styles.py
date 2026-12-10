"""Injects the theme CSS.

Our own elements (hero, cards, pills, metrics, buttons) read CSS variables from ui/theme.py.
If the app config is light-only, the light palette is always used. If the config defines light AND dark,
the variables follow the system setting via a media query and are pinned to the active Streamlit theme
when st.context.theme reports it. Native widget colors come from .streamlit/config.toml.
"""
from pathlib import Path

import streamlit as st

from ui.theme import build_css, light_only

_CONFIG = Path(__file__).resolve().parents[1] / ".streamlit" / "config.toml"


def active_mode():
    """'light' / 'dark' if Streamlit reports the active theme, else None (older versions / first run)."""
    try:
        mode = st.context.theme.type
    except Exception:
        return None
    return mode if mode in ("light", "dark") else None


def inject_styles() -> None:
    mode = "light" if light_only(_CONFIG) else active_mode()
    st.markdown(build_css(mode), unsafe_allow_html=True)
