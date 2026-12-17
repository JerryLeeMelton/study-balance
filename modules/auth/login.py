"""The Login page."""
import streamlit as st
from mysql.connector import Error
from modules.auth.auth_service import authenticate
from utils.display import show_database_error

def render():
    """Show the login form, and log the student in if the email and password are right."""
    st.header('Log in')
    with st.form('login_form'):
        email = st.text_input('Email')
        password = st.text_input('Password', type='password')
        submitted = st.form_submit_button('Log in')
    if submitted:
        try:
            uid = authenticate(email, password)
            if uid is None:
                st.error('Email or password is incorrect.')
            else:
                # Clear anything left from before, remember who logged in, and reload the app.
                st.session_state.clear()
                st.session_state['user_id'] = uid
                st.rerun()
        except Error as e:
            show_database_error(e)
