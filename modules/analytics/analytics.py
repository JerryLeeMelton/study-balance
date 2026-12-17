"""The Analytics page: workload against capacity on top, progress below.

Follows the Analytics wireframe and FR-036 to FR-048. The figures come from
analytics_service.py and the charts from charts.py.
"""
import streamlit as st
from mysql.connector import Error

from modules.analytics import charts
from modules.analytics.analytics_service import (course_progress, hours_by_course,
                                                 overall_progress, weekly_workload)
from modules.auth.session import logout, require_user
from utils.display import show_database_error


def render():
    """Load the student's figures, then show the two sections of the page."""
    user_id = require_user()
    st.header('Analytics')

    # Links under Analytics in the sidebar that jump to each section, as in the wireframe.
    st.sidebar.markdown('[Workload analysis](#workload)  \n[Progress tracking](#progress)')
    try:
        workload = weekly_workload(user_id)
        progress = overall_progress(user_id)
        # Log out if the account no longer exists.
        if workload is None or progress is None:
            logout()
        courses = course_progress(user_id)
        show_workload(workload, hours_by_course(user_id), courses)
        show_progress(progress, courses)
    except Error as error:
        show_database_error(error)


def show_workload(workload, course_hours, courses):
    """Workload analysis: this week's required hours against available hours."""
    hours = charts.hours_label
    with st.container(border=True):
        st.subheader('Workload: overdue work + next 7 days', anchor='workload')

        # Warn when required study time is more than available study time (FR-042, BR-012).
        if workload['workload_level'] == 'Overloaded':
            st.warning(f"You're overloaded this week. You need {hours(workload['extra_hours_needed'])} "
                       'more than your available study time. Consider adjusting priorities '
                       'or adding study hours on your profile.', icon='⚠️')

        # Overdue work in active courses is part of this week's open items.
        overdue = sum(course['overdue_assignments'] for course in courses
                      if course['course_status'] == 'Active')
        capacity = workload['daily_study_capacity']

        # Five boxes with this week's main figures.
        open_items, required, available, extra, level = st.columns(5)
        open_items.metric('Open items', workload['open_items'], border=True,
                          delta=f'{overdue} overdue', delta_color='off', delta_arrow='off')
        required.metric('Required', hours(workload['required_hours']), border=True)
        available.metric('Available', hours(workload['available_hours']), border=True,
                         delta=f'{hours(capacity)} × 7 days', delta_color='off', delta_arrow='off')
        extra.metric('Extra needed', hours(workload['extra_hours_needed']), border=True)
        level.metric(workload['workload_level'], f"{workload['workload_percent']}%", border=True,
                     help='Required hours as a percentage of available hours.')

        st.markdown('**Workload level**')
        charts.show_workload_level(workload['workload_percent'], workload['workload_level'])

        st.markdown('**Required hours by course**')
        if not course_hours:
            st.info('No active courses yet. Add a course to see your hours by course.')
        elif workload['required_hours'] == 0:
            st.info('Nothing is overdue or due in the next 7 days.')
        else:
            charts.show_hours_by_course(course_hours)


def show_progress(progress, courses):
    """Progress tracking: assignments by status, then progress for each course."""
    with st.container(border=True):
        total = progress['total_assignments']
        if total == 0:
            st.subheader('Progress', anchor='progress')
            st.info('No assignments yet. Add assignments to track your progress.')
            return

        st.subheader(f"Progress: {total} assignments, {progress['completion_rate']}% complete",
                     anchor='progress')
        charts.show_status_bar(progress)
        st.caption(f"{progress['overdue_assignments']} overdue, counted inside the "
                   f"{progress['pending_assignments']} unfinished · "
                   f"{charts.hours_label(progress['remaining_hours'])} of work remaining")

        st.markdown('**Progress by course**')
        charts.show_course_progress(courses)
