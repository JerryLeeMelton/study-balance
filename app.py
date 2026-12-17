# StudyBalance starts here. Run it with: streamlit run app.py
#
# This file sets the look of the app, builds the sidebar menu and shows the chosen page.
# Streamlit runs it again, from top to bottom, whenever the student clicks or changes something.
#
# Each folder in modules/ is one part of the app. Most have two main files:
#     courses.py           the page: what the student sees and clicks
#     courses_service.py   the data: reads from and saves to the database
#
# Codes in the comments, such as FR-007 or BR-001, are the numbered requirements (FR) and
# business rules (BR) in the project documentation.

import streamlit as st
from modules.auth.session import current_user_id, logout
from modules.auth import login, registration
from modules.profile import profile
from modules.dashboard import dashboard
from modules.calendar import calendar
from modules.analytics import analytics
from modules.courses import courses
from modules.assignments import assignments
from utils.navigation import PAGE_KEY, go_to_page

st.set_page_config(page_title='StudyBalance', layout='wide')

# Set the fonts and the look of the sidebar buttons, using CSS (the styling language of web pages).
st.markdown('''<style>
[data-testid="stAppViewContainer"], [data-testid="stSidebar"], [data-testid="stDialog"] {
    font-family: Inter, "Segoe UI", Arial, sans-serif;
}
[data-testid="stAppViewContainer"] :is(button,input,textarea,h1,h2,h3,p),
[data-testid="stSidebar"] :is(button,h1,h2,h3,p),
[data-testid="stDialog"] :is(button,h1,h2,h3,p) { font-family: inherit; }
[data-testid="stSidebar"] [data-testid="stButton"] button,
[data-testid="stSidebar"] [data-testid="stButton"] button > div { justify-content: flex-start; }
[data-testid="stSidebar"] [data-testid="stButton"] button[kind="primary"] { background: #EEF2FF; color: #3730A3; border-color: #C7D2FE; }
</style>''', unsafe_allow_html=True)

# The ID of the student who is logged in, or None if nobody is.
uid = current_user_id()

# The pages in the menu. Before logging in, only Login and Registration are available.
pages = {
    'Login': login,
    'Registration': registration
} if uid is None else {
    'Dashboard': dashboard,
    'Courses': courses,
    'Assignments': assignments,
    'Calendar': calendar,
    'Analytics': analytics,
    'Profile': profile
}

# The symbol next to each page's name in the menu.
icons = {
    'Login': '→',
    'Registration': '+',
    'Dashboard': '🏠',
    'Courses': '📚',
    'Assignments': '☷',
    'Calendar': '▦',
    'Analytics': '📊',
    'Profile': '◉'
}

# Choose the page to start on: Login at first, then the Dashboard after logging in.
if st.session_state.get(PAGE_KEY) not in pages:
    st.session_state[PAGE_KEY] = 'Login' if uid is None else 'Dashboard'

# The sidebar: the app's name, a button for each page, and Log out.
with st.sidebar:
    st.subheader('StudyBalance', anchor=False)
    st.caption('Study smarter. Stay balanced.')
    st.divider()
    st.caption('ACCOUNT' if uid is None else 'WORKSPACE')
    for page in pages:
        if uid is not None and page == 'Profile':
            st.divider()
            st.caption('ACCOUNT')
        # The button for the current page is highlighted ("primary").
        st.button(f'{icons[page]}  {page}', key=f'nav_{page}',
                  type='primary' if st.session_state[PAGE_KEY] == page else 'secondary',
                  width='stretch', on_click=go_to_page, args=(page,))
    if uid is not None:
        st.divider()
        if st.button('↪  Log out', key='nav_logout', width='stretch'):
            logout()

# Show the chosen page. Every page file has a render() function that draws the page.
pages[st.session_state[PAGE_KEY]].render()
