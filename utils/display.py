"""Messages and styling shared by the pages."""
import logging
import re
from contextlib import contextmanager

import streamlit as st
from mysql.connector import Error, errorcode

logger = logging.getLogger(__name__)

# Text colors for assignment priorities.
PRIORITY_COLORS = {'High': '#B91C1C', 'Medium': '#C2410C', 'Low': '#15803D'}

# MySQL errors that mean the database is missing or older than the code.
OUTDATED_DATABASE_ERRORS = (errorcode.ER_BAD_DB_ERROR, errorcode.ER_NO_SUCH_TABLE,
                            errorcode.ER_BAD_FIELD_ERROR)


def show_database_error(error):
    """Explain a database error on the page and print the details in the terminal."""
    logger.error('Database error: %s', error)
    if error.errno in OUTDATED_DATABASE_ERRORS:
        st.error('Your database is missing or out of date. To rebuild it, run '
                 '`python -m database.setup_database` in the terminal. This erases '
                 'everything in it and reloads the sample data.')
    else:
        st.error('A database error occurred. Check that MySQL is running, then refresh the page.')


# @contextmanager is what lets show_errors() be used in a "with" line.
@contextmanager
def show_errors():
    """Show a message on the page if the code inside `with show_errors():` fails.

    Invalid input raises a ValueError with a message for the student.
    """
    try:
        yield
    except ValueError as error:
        st.error(str(error))
    except Error as error:
        show_database_error(error)


def save_message(text):
    """Reload the page to show the saved changes, with a success message and fresh forms."""
    st.session_state['saved_message'] = text
    st.session_state['form_version'] = form_version() + 1
    st.rerun()


def show_saved_message():
    """Show the message from save_message(), once."""
    if 'saved_message' in st.session_state:
        st.success(st.session_state.pop('saved_message'))


def form_version():
    """A number that goes up after every save. Use it in widget keys to reset them."""
    return st.session_state.get('form_version', 0)


def course_color(color):
    """Return the course's color, or gray if it has none."""
    return color if re.fullmatch(r'#[0-9a-fA-F]{6}', color or '') else '#64748B'


def plain_text(text):
    """Stop symbols like * and # in text typed by users from being read as Markdown formatting."""
    return re.sub(r'([^\w\s]|_)', r'\\\1', text)


def show_banner(text, background, color):
    """Show a short line of our own text in a colored box. Don't pass in text typed by users."""
    st.markdown(f'<div style="background-color: {background}; color: {color}; padding: 12px 16px; '
                f'border-radius: 6px; margin-bottom: 12px; font-weight: 500;">{text}</div>',
                unsafe_allow_html=True)
