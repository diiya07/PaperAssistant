"""Sign-in gate for a deployed server. With AUTH_MODE=off (the default) it does nothing at all."""
from typing import Optional

import streamlit as st

from core.auth import AuthConfigError, Identity, auth_mode, history_enabled, resolve_identity
from core.security import badge_md, escape_markdown, get_secret


def require_login(log) -> Optional[Identity]:
    """Stop the app unless the person is signed in (only when a login mode is configured). Returns the identity."""
    try:
        mode = auth_mode()
        history_enabled(mode)                              # raises when history is asked for without a login mode
        if mode == "off":
            return None
        if mode == "oidc":
            identity = resolve_identity(mode, st_user=getattr(st, "user", None))
        else:
            identity = resolve_identity(mode, headers=dict(st.context.headers), secret=get_secret("TRUSTED_PROXY_SECRET"))
    except AuthConfigError as exc:
        st.error(escape_markdown(str(exc)))
        st.stop()
    except Exception as exc:                               # never show internals, never let anyone in by accident
        log.error("sign-in check failed: %s", type(exc).__name__)
        st.error("Sign-in could not be checked, so the app is closed. Please contact the administrator.")
        st.stop()
    if identity is None:
        with st.container(border=True):
            st.markdown("#### Sign in required")
            if mode == "oidc":
                st.info("Please sign in to access your research workspace.")
                if st.button("Sign in", type="primary"):
                    st.login()
            else:
                st.error("Access denied. Open this app through your organisation's sign-in page.")
        st.stop()
    return identity


def account_line(identity: Optional[Identity]) -> None:
    """Who is signed in, with a sign-out button for the built-in login. Shown in the sidebar."""
    if identity is None:
        return
    with st.container(border=True):
        st.markdown(badge_md(["Signed in as " + identity.display], color="blue"))
        if identity.method == "oidc" and st.button("Sign out", key="signout", use_container_width=True):
            st.logout()
