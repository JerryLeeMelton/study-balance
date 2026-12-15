import streamlit as st

from zoneinfo import available_timezones
from functools import lru_cache

@lru_cache(maxsize=1)
def get_timezones():
    return sorted(available_timezones())

def get_browser_timezone():
    timezone = st.context.timezone

    if timezone in get_timezones():
        return timezone

    return 'UTC'