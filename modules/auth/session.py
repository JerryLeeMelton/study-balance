"""Keeps track of who is logged in.

st.session_state is the app's memory for one visit. It is lost when the student logs out or
refreshes the browser.
"""
import streamlit as st

def current_user_id():
    """The ID of the student who is logged in, or None."""
    return st.session_state.get('user_id')

def require_user():
    """Return the student's ID, or stop the page if nobody is logged in.

    Every page except Login and Registration calls this first.
    """
    uid = current_user_id()
    if uid is None:
        st.error('Please log in first.')
        st.stop()
    return uid

def logout():
    """Forget everything about this visit, which brings back the Login page."""
    st.session_state.clear()
    st.rerun()
