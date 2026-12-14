import streamlit as st
from modules.auth.session import current_user_id, logout
from modules.auth import login, registration
from modules.profile import profile
from modules.calendar import calendar

st.set_page_config(page_title='StudyBalance',layout='wide')
st.sidebar.title('StudyBalance')
if current_user_id() is None:
    page=st.sidebar.radio('Navigation',['Login','Registration'])
    (login if page=='Login' else registration).render()
else:
    if st.sidebar.button('Log out'): logout()
    page=st.sidebar.radio('Navigation',['Profile','Calendar'])
    (profile if page=='Profile' else calendar).render()
