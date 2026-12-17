"""The Dashboard: the home page after logging in (FR-049 to FR-055).

Follows the Dashboard wireframe, which answers three questions in order:
am I overloaded, how am I doing overall, and what is due next?
"""
import pandas as pd
import streamlit as st
from mysql.connector import Error

from modules.analytics.analytics_service import course_progress, overall_progress, weekly_workload
from modules.analytics.charts import hours_label, show_course_progress
from modules.assignments.assignments import assignment_form
from modules.assignments.assignments_service import get_assignment_types
from modules.auth.auth_service import get_profile
from modules.auth.session import logout, require_user
from modules.courses.courses_service import get_courses
from modules.dashboard.dashboard_service import (
    due_label, get_overdue, get_priority_tasks, get_unfinished_assignments, get_upcoming)
from utils.dates import local_today
from utils.display import plain_text, show_database_error, show_errors, show_saved_message
from utils.navigation import go_to_page

# The color of each urgency in the Priority tasks table.
URGENCY_COLORS = {'Overdue': 'red', 'Critical': 'red', 'Urgent': 'orange', 'Upcoming': 'blue',
                  'Normal': 'gray'}


def render():
    """Load the student's figures and assignments, then show each section of the page."""
    user_id = require_user()
    title, button = st.columns([3, 1], vertical_alignment='center')
    title.header('Dashboard')
    if button.button('New assignment', icon=':material/add:', type='primary', width='stretch'):
        show_new_assignment(user_id)
    show_saved_message()

    try:
        workload = weekly_workload(user_id)
        progress = overall_progress(user_id)
        # Log out if the account no longer exists.
        if workload is None or progress is None:
            logout()
        courses = course_progress(user_id)
        assignments = get_unfinished_assignments(user_id)
    except Error as error:
        show_database_error(error)
        return

    if progress['active_courses'] == 0:
        st.info('You have no active courses. Add a course to start tracking your work.')
        page_link('Add a course', 'Courses')

    show_workload(workload)
    show_totals(progress, workload)
    show_assignments(assignments)
    show_progress(progress, courses)


@st.dialog('New assignment', width='large')
def show_new_assignment(user_id):
    """The form from the Assignments page, in a pop-up (FR-055)."""
    with show_errors():
        # The form needs today's date, the active courses and the assignment types.
        today = local_today(get_profile(user_id)['time_zone'])
        courses = {course['course_id']: course['course_name'] for course in get_courses(user_id)
                   if course['status'] == 'Active'}
        types = {row['type_id']: row['name'] for row in get_assignment_types()}
        assignment_form(user_id, courses, types, today)


def page_link(label, page):
    """A button that opens another page."""
    st.button(label, key=f'dashboard_{label}', on_click=go_to_page, args=(page,))


def show_workload(workload):
    """This week's required hours against available hours, with a warning if overloaded (FR-053)."""
    message = (f"**{workload['workload_level']} {workload['workload_percent']}%:** "
               f"{hours_label(workload['required_hours'])} due in the next 7 days, overdue included; "
               f"{hours_label(workload['available_hours'])} available")
    if workload['workload_level'] == 'Overloaded':
        st.warning(message, icon='⚠️')
    else:
        st.success(message, icon='✅')


def show_totals(progress, workload):
    """The eight totals (FR-049, FR-054)."""
    first_row = {
        'Active courses': progress['active_courses'],
        'Total assignments': progress['total_assignments'],
        'Pending': progress['pending_assignments'],
        'Completed': progress['completed_assignments'],
    }
    second_row = {
        'Overdue': progress['overdue_assignments'],
        'Completion rate': f"{progress['completion_rate']}%",
        'Weekly workload': f"{workload['workload_percent']}%",
        'Remaining hours': hours_label(progress['remaining_hours']),
    }
    for totals in (first_row, second_row):
        for column, (label, value) in zip(st.columns(4), totals.items()):
            column.metric(label, value, border=True)
    st.caption('Assignment totals include archived courses. The weekly workload and the lists below '
               'only count active courses.')


def show_assignments(assignments):
    """What to do next: priority tasks on the left, overdue and upcoming on the right."""
    overdue = get_overdue(assignments)
    upcoming = get_upcoming(assignments)

    left, right = st.columns([3, 2])
    with left.container(border=True, height='stretch'):
        st.subheader('Priority tasks', anchor=False)
        show_table(get_priority_tasks(assignments), ['Assignment', 'Course', 'Due', 'Urgency'],
                   'Nothing to do right now.')
        page_link('View all assignments', 'Assignments')

    with right.container(border=True, height='stretch'):
        st.subheader(f'Overdue ({len(overdue)})', anchor=False)
        show_table(overdue, ['Assignment', 'Due'], 'Nothing is overdue.')
        st.subheader(f'Upcoming deadlines ({len(upcoming)})', anchor=False)
        show_table(upcoming, ['Assignment', 'Due'], 'Nothing is due in the next 7 days.')
        page_link('Open calendar', 'Calendar')


def show_table(assignments, columns, empty_message):
    """A table of assignments with the chosen columns, or a message if there are none."""
    if not assignments:
        st.caption(empty_message)
        return
    table = pd.DataFrame([{
        'Assignment': plain_text(row['title']),
        'Course': plain_text(row['course_name']),
        'Due': due_label(row['days_until_due']),
        'Urgency': f":{URGENCY_COLORS[row['urgency']]}[{row['urgency']}]",
    } for row in assignments])
    st.table(table[columns], border='horizontal')


def show_progress(progress, courses):
    """Overall progress, then progress for each course (FR-054)."""
    with st.container(border=True):
        st.subheader('Progress', anchor=False)
        total = progress['total_assignments']
        if total == 0:
            st.caption('No assignments yet. Add assignments to track your progress.')
        else:
            st.progress(progress['completion_rate'] / 100,
                        text=f"**Overall:** {progress['completed_assignments']} of {total} "
                             f"assignments completed ({progress['completion_rate']}%)")
            st.markdown('**Progress by course**')
            show_course_progress(courses)
        with st.container(horizontal=True):
            page_link('View courses', 'Courses')
            page_link('View analytics', 'Analytics')
