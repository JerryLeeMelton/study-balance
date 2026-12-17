"""Time zones for the Registration and Profile pages."""
from functools import lru_cache
from zoneinfo import available_timezones

import streamlit as st


# lru_cache remembers the list, so it is only built once.
@lru_cache(maxsize=1)
def get_timezones():
    """Every time zone name in alphabetical order, for example America/Chicago."""
    return sorted(available_timezones())


def get_browser_timezone():
    """The time zone of the student's browser, or UTC if it isn't known."""
    timezone = st.context.timezone
    return timezone if timezone in get_timezones() else 'UTC'
