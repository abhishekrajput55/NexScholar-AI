"""Optional shared-password gate for a deployed copy of the app."""
import hmac
import time

import streamlit as st

FAIL_DELAY_SECONDS = 1.0


def password_ok(entered, expected):
    """True when no password is configured, or when the entered one matches."""
    if not expected:
        return True
    return hmac.compare_digest(str(entered).encode("utf-8"), str(expected).encode("utf-8"))


def require_password(expected):
    """Show a password box until the right password is entered. Returns True when allowed."""
    if not expected or st.session_state.get("unlocked"):
        return True
    st.title("NexScholar AI")
    with st.form("unlock_form"):
        entered = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Unlock")
    if submitted:
        if password_ok(entered, expected):
            st.session_state["unlocked"] = True
            st.rerun()
        time.sleep(FAIL_DELAY_SECONDS)  # slows down guessing
        st.error("Wrong password.")
    return False