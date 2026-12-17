"""The Calendar page: deadlines by month or week, and a list of what's coming up (FR-030 to FR-035)."""
from calendar import MONDAY, Calendar, month_name
from datetime import date, timedelta
from html import escape

import streamlit as st
from mysql.connector import Error

from modules.auth.auth_service import get_profile
from modules.auth.session import logout, require_user
from modules.calendar import calendar_styles as styles
from modules.calendar.calendar_service import (
    get_events, get_upcoming, group_by_day, period_bounds, previous_period)
from modules.courses.courses_service import get_courses
from utils.dates import local_today, urgency
from utils.display import course_color, show_database_error

# Text colors in the assignment details pop-up.
URGENCY_COLORS = {'Completed': 'green', 'Overdue': 'red', 'Critical': 'red', 'Urgent': 'orange'}
PRIORITY_COLORS = {'High': 'red', 'Medium': 'orange', 'Low': 'green'}

# How many years you can move backward and forward from today.
YEARS_EACH_WAY = 5


def render():
    """The whole page: the toolbar, the calendar grid, then the upcoming deadlines."""
    user_id = require_user()
    st.header('Calendar')
    st.caption('Keep track of assignments and upcoming deadlines.')

    try:
        profile = get_profile(user_id)
        # Log out if the account no longer exists.
        if profile is None:
            logout()
        today = local_today(profile['time_zone'])
        view, course_id, start, end = show_toolbar(today, get_courses(user_id))
        # Clicking an assignment in the grid or in the upcoming list opens its details below.
        clicked = show_grid(get_events(user_id, start, end, course_id), view, start, end, today)
        clicked = show_upcoming(get_upcoming(user_id, today, course_id), today) or clicked
    except Error as error:
        show_database_error(error)
        return

    st.caption('🔴 Overdue · 🟠 Multiple deadlines · Select an assignment for details')
    if clicked:
        show_details(clicked, today)


def add_css(css):
    """Add styling to the page."""
    st.markdown(f'<style>{css}</style>', unsafe_allow_html=True)


# -----------------------------------------------------------------------------
# Toolbar
#
# These st.session_state values remember where the student is in the calendar:
#     calendar_date       the date being shown, as its month or its week
#     picker_open         whether the date picker is open
#     picker_month/year   the month shown inside the date picker
# -----------------------------------------------------------------------------

def show_toolbar(today, courses):
    """The controls above the grid. Returns the view, the course ID and the first and end dates."""
    add_css(styles.PICKER)
    today_col, previous_col, next_col, picker_col, view_col, course_col = st.columns(
        [0.50, 0.18, 0.18, 1.65, 1.15, 2.8], gap=None)

    view = view_col.segmented_control('View', ['Month', 'Week'], default='Month',
                                      label_visibility='collapsed', key='calendar_view') or 'Month'
    names = {None: 'All courses'}
    names.update({course['course_id']: course['course_name'] for course in courses})
    course_id = course_col.selectbox('Course', list(names), format_func=names.get,
                                     label_visibility='collapsed', key='calendar_course')

    # The earliest and latest dates the student can go to.
    first_date = date(today.year - YEARS_EACH_WAY, 1, 1)
    last_date = date(today.year + YEARS_EACH_WAY, 12, 31)
    # The first time the page opens, show today.
    if 'calendar_date' not in st.session_state:
        st.session_state['calendar_date'] = today
    if 'picker_month' not in st.session_state:
        show_current_month_in_picker()
    shown = st.session_state['calendar_date']
    start, end = period_bounds(shown, view)

    today_col.button('Today', width='stretch', key='calendar_today', on_click=go_to, args=(today,))
    # The first and last weeks can start or end outside the allowed dates, so stay inside them.
    previous_col.button('', icon=':material/chevron_left:', help='Previous period', width='stretch',
                        key='calendar_prev', disabled=start <= first_date, on_click=go_to,
                        args=(max(previous_period(shown, view), first_date),))
    next_col.button('', icon=':material/chevron_right:', help='Next period', width='stretch',
                    key='calendar_next', disabled=end > last_date, on_click=go_to, args=(end,))

    with picker_col.popover(period_label(start, end, view), width=250, key='picker_open',
                            on_change=show_current_month_in_picker):
        with st.container(key='calendar_mini_picker'):
            show_date_picker(shown, today, view, first_date, last_date)
    return view, course_id, start, end


def go_to(day):
    """Show the month or week containing this day, and close the date picker."""
    st.session_state['calendar_date'] = day
    st.session_state['picker_open'] = False
    show_current_month_in_picker()


def show_current_month_in_picker():
    """Set the date picker to the month shown in the calendar."""
    shown = st.session_state['calendar_date']
    st.session_state['picker_month'] = shown.month
    st.session_state['picker_year'] = shown.year


def move_picker(months):
    """Move the date picker forward or backward by a number of months."""
    # Count everything in months, so that going past December also changes the year.
    month_count = st.session_state['picker_year'] * 12 + st.session_state['picker_month'] - 1 + months
    st.session_state['picker_year'] = month_count // 12
    st.session_state['picker_month'] = month_count % 12 + 1


def period_label(start, end, view):
    """For example "December 2026", or "Dec 14 – 20, 2026" for a week."""
    if view == 'Month':
        return f'{start:%B %Y}'
    last = end - timedelta(days=1)
    if start.year != last.year:
        return f'{start:%b} {start.day}, {start.year} – {last:%b} {last.day}, {last.year}'
    if start.month != last.month:
        return f'{start:%b} {start.day} – {last:%b} {last.day}, {last.year}'
    return f'{start:%b} {start.day} – {last.day}, {last.year}'


def show_date_picker(shown, today, view, first_date, last_date):
    """A small month calendar. Clicking a day goes to it."""
    left, month_col, year_col, right = st.columns([1, 3.3, 2.2, 1], gap='small')
    month = month_col.selectbox('Month', range(1, 13), format_func=lambda value: month_name[value],
                                key='picker_month', label_visibility='collapsed')
    year = year_col.selectbox('Year', range(first_date.year, last_date.year + 1),
                              key='picker_year', label_visibility='collapsed')
    left.button('', icon=':material/chevron_left:', help='Previous month', width='stretch',
                key='mini_nav_prev', disabled=(year, month) == (first_date.year, 1),
                on_click=move_picker, args=(-1,))
    right.button('', icon=':material/chevron_right:', help='Next month', width='stretch',
                 key='mini_nav_next', disabled=(year, month) == (last_date.year, 12),
                 on_click=move_picker, args=(1,))

    for column, name in zip(st.columns(7, gap='small'), ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su']):
        column.markdown(f'<div class="mini-weekday">{name}</div>', unsafe_allow_html=True)

    # The words in the container keys (active, selected, today) choose the CSS for each one.
    for week in Calendar(MONDAY).monthdatescalendar(year, month):
        week_kind = 'active' if view == 'Week' and shown in week else 'normal'
        with st.container(key=f'mini_week_{week_kind}_{week[0]:%Y%m%d}'):
            for column, day in zip(st.columns(7, gap='small'), week):
                day_kind = 'selected' if day == shown else 'today' if day == today else 'normal'
                with column.container(key=f'mini_day_{day_kind}_{day:%Y%m%d}'):
                    st.button(str(day.day), key=f'picker_{day:%Y%m%d}', width='stretch',
                              help=f'{day:%A, %B %d, %Y}', disabled=day.month != month,
                              on_click=go_to, args=(day,))


# -----------------------------------------------------------------------------
# Month and week grid
# -----------------------------------------------------------------------------

def show_grid(assignments, view, start, end, today):
    """Draw the calendar. Returns the assignment that was clicked, or None."""
    add_css(styles.GRID + ''.join(
        styles.event_style(f"cal_event_{row['assignment_id']}", course_color(row['color']))
        for row in assignments))
    show_course_legend(assignments)

    # The grid is a list of weeks, each with 7 days. The Week view has just one.
    if view == 'Month':
        weeks = Calendar(MONDAY).monthdatescalendar(start.year, start.month)
    else:
        weeks = [[start + timedelta(days=i) for i in range(7)]]
    due_on = group_by_day(assignments)

    clicked = None
    with st.container(key='calendar_grid'):
        for column, name in zip(st.columns(7, gap='small'),
                                ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']):
            column.markdown(f'<div class="cal-weekday">{name}</div>', unsafe_allow_html=True)
        for week in weeks:
            # Every day in a week is as tall as its busiest day (heights are in pixels).
            most_due = max(len(due_on.get(day, [])) for day in week)
            height = max(112 if view == 'Month' else 220, 86 + most_due * 44)
            for column, day in zip(st.columns(7, gap='small'), week):
                with column:
                    in_period = start <= day < end
                    clicked = show_day(day, due_on.get(day, []), height, view, in_period, today) or clicked
    return clicked


def show_course_legend(assignments):
    """The color of each course on screen. Names are escaped because students type them."""
    colors = {row['course_name']: course_color(row['color']) for row in assignments}
    st.markdown(' &nbsp; '.join(f'<span style="color:{color}">●</span> {escape(name)}'
                                for name, color in colors.items()), unsafe_allow_html=True)


def show_day(day, assignments, height, view, in_period, today):
    """One day in the grid. Returns the assignment that was clicked, or None."""
    # The word in the container key chooses its CSS.
    if day == today:
        kind = 'today'
    elif len(assignments) > 1:
        kind = 'busy'
    elif day.weekday() >= 5:
        kind = 'weekend'
    else:
        kind = 'day'

    clicked = None
    with st.container(height=height, border=True, key=f'cal_{kind}_{day:%Y%m%d}'):
        # Days from the month before or after only show their number.
        if not in_period:
            st.caption(str(day.day))
            return None

        label = f'{day:%b %d}' if view == 'Week' else day.day
        date_class = 'cal-date-today' if day == today else ''
        count = f'<span class="cal-busy-count">{len(assignments)} due</span>' if len(assignments) > 1 else ''
        st.markdown(f'<div class="cal-date"><span class="{date_class}">{label}</span>{count}</div>',
                    unsafe_allow_html=True)
        # A button for each assignment due that day, with a red dot if it's overdue.
        for row in assignments:
            overdue = urgency(row['due_date'], row['status'], today) == 'Overdue'
            if st.button(('🔴 ' if overdue else '') + row['title'], width='stretch',
                         key=f"cal_event_{row['assignment_id']}",
                         help=f"{row['course_name']} · {row['title']}"):
                clicked = row
    return clicked


# -----------------------------------------------------------------------------
# Upcoming deadlines and assignment details
# -----------------------------------------------------------------------------

def show_upcoming(assignments, today):
    """List the upcoming deadlines. Returns the assignment that was clicked, or None."""
    clicked = None
    with st.expander(f'Upcoming deadlines ({len(assignments)})', expanded=bool(assignments)):
        if not assignments:
            st.caption('No upcoming deadlines.')
        add_css(styles.UPCOMING + ''.join(
            styles.upcoming_style(f"upcoming_{row['assignment_id']}", course_color(row['color']))
            for row in assignments))
        with st.container(key='calendar_upcoming'):
            for row in assignments:
                due = row['due_date']
                days = (due - today).days
                time_left = 'Today' if days == 0 else '1 day' if days == 1 else f'{days} days'
                label = '  ·  '.join([f'{due:%b} {due.day}, {due.year}', row['course_name'],
                                      short_title(row), time_left])
                if st.button(label, key=f"upcoming_{row['assignment_id']}", width='stretch',
                             help=row['title']):
                    clicked = row
    return clicked


def short_title(assignment):
    """The title without the course name, for titles like "Python: Final Quiz"."""
    title, course_name = assignment['title'], assignment['course_name']
    if title.lower().startswith(f'{course_name}:'.lower()):
        title = title[len(course_name) + 1:]
    if title.lower().endswith(f'({course_name})'.lower()):
        title = title[:-len(course_name) - 2]
    return title.strip()


@st.dialog('Assignment details')
def show_details(assignment, today):
    """A pop-up with everything about one assignment (FR-034)."""
    status, priority = assignment['status'], assignment['priority']
    level = urgency(assignment['due_date'], status, today)

    st.subheader(assignment['title'])
    st.caption(f"{assignment['course_name']} · {assignment['assignment_type']}")
    left, right = st.columns(2)
    left.markdown(f"**Due date:** {assignment['due_date']:%b %d, %Y}")
    right.markdown('**Status:** ' + (':green[Completed]' if status == 'Completed' else status))
    left.markdown(f'**Priority:** :{PRIORITY_COLORS[priority]}[{priority}]')
    right.markdown(f"**Estimated hours:** {assignment['estimated_hours']:g}")
    color = URGENCY_COLORS.get(level)
    st.markdown('**Urgency:** ' + (f':{color}[{level}]' if color else level))
    st.divider()
    st.markdown('**Description**')
    st.text(assignment['description'] or '—')
    st.markdown('**Notes**')
    st.text(assignment['notes'] or '—')
    if st.button('Close', width='stretch', key='calendar_close_details'):
        st.rerun()
