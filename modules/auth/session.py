import streamlit as st

def current_user_id():
    return st.session_state.get('user_id')

def require_user():
    uid = current_user_id()
    if uid is None:
        st.error('Please log in first.')
        st.stop()
    return uid

def logout():
    st.session_state.clear()
    st.rerun()
