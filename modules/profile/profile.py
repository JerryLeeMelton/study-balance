"""The Profile page, where a student can change their details."""
import streamlit as st
from mysql.connector import Error, errorcode
from modules.auth.session import require_user, logout
from modules.auth.auth_service import get_profile
from modules.profile.profile_service import update_profile
from utils.display import show_database_error
from utils.timezones import get_timezones

def render():
    """Show the student's details in a form, and save any changes."""
    uid = require_user()
    st.header('Profile')

    try:
        user = get_profile(uid)
        # Log out if the account no longer exists.
        if user is None:
            logout()
        timezones = get_timezones()
        with st.form('profile_form'):
            first = st.text_input('First name', user['first_name'])
            last = st.text_input('Last name', user['last_name'])
            email = st.text_input('Email', user['email'])
            hours = st.number_input('Study hours per day', 0.1, 24.0, user['daily_study_capacity'], 0.1, '%.1f')
            zone = st.selectbox('Time zone', options=timezones, index=timezones.index(user['time_zone']))
            submitted = st.form_submit_button('Save changes')
        if submitted:
            update_profile(uid, first, last, email, hours, zone)
            st.success('Profile saved.')
    except ValueError as e:
        st.error(str(e))
    except Error as e:
        # ER_DUP_ENTRY means another account already uses this email.
        if e.errno == errorcode.ER_DUP_ENTRY:
            st.error('Email already registered.')
        else:
            show_database_error(e)
