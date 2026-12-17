import streamlit as st
from modules.auth.session import current_user_id, logout
from modules.auth import login, registration
from modules.profile import profile
from modules.calendar import calendar
from modules.analytics import analytics
from modules.courses import courses
from modules.assignments import assignments

st.set_page_config(page_title='StudyBalance', layout='wide')

# Keep the existing router; buttons only change its selected page.
st.markdown('''<style>
[data-testid="stAppViewContainer"], [data-testid="stSidebar"], [data-testid="stDialog"] {
    font-family: Inter, "Segoe UI", Arial, sans-serif;
}
[data-testid="stAppViewContainer"] :is(button,input,textarea,h1,h2,h3,p),
[data-testid="stSidebar"] :is(button,h1,h2,h3,p),
[data-testid="stDialog"] :is(button,h1,h2,h3,p) { font-family: inherit; }
[data-testid="stSidebar"] [data-testid="stButton"] button { justify-content: flex-start; text-align: left; }
[data-testid="stSidebar"] [data-testid="stButton"] button[kind="primary"] { background: #EEF2FF; color: #3730A3; border-color: #C7D2FE; }
</style>''', unsafe_allow_html=True)

uid = current_user_id()
pages = {
    'Login': login,
    'Registration': registration
} if uid is None else {
    'Courses': courses,
    'Assignments': assignments,
    'Calendar': calendar,
    'Analytics': analytics,
    'Profile': profile
}
icons = {
    'Login': '→',
    'Registration': '+',
    'Courses': '📚',
    'Assignments': '☷',
    'Calendar': '▦',
    'Analytics': '📊',
    'Profile': '◉'
}
state_key = 'studybalance_page'
if st.session_state.get(state_key) not in pages:
    st.session_state[state_key] = 'Login' if uid is None else 'Profile'

def navigate(page):
    st.session_state[state_key] = page

with st.sidebar:
    st.subheader('StudyBalance', anchor=False)
    st.caption('Study smarter. Stay balanced.')
    st.divider()
    if uid is None:
        st.caption('ACCOUNT')
    else:
        st.caption('WORKSPACE')
    for page in pages:
        if uid is not None and page == 'Profile':
            st.divider()
            st.caption('ACCOUNT')
        st.button(f'{icons[page]}  {page}', key=f'nav_{page}',
                  type='primary' if st.session_state[state_key] == page else 'secondary',
                  use_container_width=True, on_click=navigate, args=(page,))
    if uid is not None:
        st.divider()
        if st.button('↪  Log out', key='nav_logout', use_container_width=True):
            logout()

pages[st.session_state[state_key]].render()
