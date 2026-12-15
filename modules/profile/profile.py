import streamlit as st
from mysql.connector import Error
from modules.auth.session import require_user, logout
from modules.auth.auth_service import get_profile
from modules.profile.profile_service import update_profile
from utils.timezones import get_timezones

def render():
    uid = require_user()
    st.header('Profile')

    user = get_profile(uid)

    timezones = get_timezones()
    user_timezone = user['time_zone']

    try:        
        if not user:
            logout()
        with st.form('profile_form'):
            first = st.text_input('First name', user['first_name'])
            last = st.text_input('Last name', user['last_name'])
            email = st.text_input('Email', user['email'])
            hours = st.number_input('Study hours per day', 0.1, 24.0, float(user['daily_study_capacity']), 0.1)
            zone = st.selectbox('Time zone', options=timezones, index=timezones.index(user_timezone))
            #zone = st.text_input('Time zone', user['time_zone'])
            submitted = st.form_submit_button('Save changes')
        if submitted:
            update_profile(uid,first,last,email,hours,zone)
            st.success('Profile saved.')
    except ValueError as e:
        st.error(str(e))
    except Error as e:
        st.error('Email already registered.' if e.errno == 1062 else 'Database operation failed.')
