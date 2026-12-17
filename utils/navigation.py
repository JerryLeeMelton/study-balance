"""Moves between pages. Used by the sidebar, and by links from one page to another."""
import streamlit as st

# The name of the page being shown is kept in st.session_state under this key.
PAGE_KEY = 'studybalance_page'


def go_to_page(page):
    """Show another page. Use it as a button's on_click, for example:

    st.button('View courses', on_click=go_to_page, args=('Courses',))
    """
    st.session_state[PAGE_KEY] = page
