from functools import lru_cache
from zoneinfo import available_timezones

import streamlit as st


@lru_cache(maxsize=1)
def get_timezones():
    return sorted(available_timezones())


def get_browser_timezone():
    timezone = st.context.timezone
    return timezone if timezone in get_timezones() else 'UTC'
