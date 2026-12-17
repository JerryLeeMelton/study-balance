import streamlit as st
from mysql.connector import Error, errorcode
from modules.auth.auth_service import register
from utils.display import show_database_error
from utils.timezones import get_timezones, get_browser_timezone

def render():
    st.header('Create account')

    timezones = get_timezones()

    with st.form('registration_form', clear_on_submit=False):
        first = st.text_input('First name')
        last = st.text_input('Last name')
        email = st.text_input('Email')
        password = st.text_input('Password', type='password')
        confirm = st.text_input('Confirm password', type='password')
        hours = st.number_input('Study hours per day', 0.1, 24.0, 4.0, 0.1)
        zone = st.selectbox('Time zone', options=timezones, index=timezones.index(get_browser_timezone()))
        submitted = st.form_submit_button('Create account')
    if submitted:
        try:
            register(first,last,email,password,confirm,hours,zone)
            st.success('Account created. Select Login to sign in.')
        except ValueError as e:
            st.error(str(e))
        except Error as e:
            if e.errno == errorcode.ER_DUP_ENTRY:
                st.error('Email already registered.')
            else:
                show_database_error(e)
