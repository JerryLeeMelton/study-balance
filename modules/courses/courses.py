"""The Courses page.

Developer: Ana (Task #7). Requirements: FR-007 to FR-012, BR-001, BR-009, BR-011, BR-013.
"""
from html import escape

import pandas as pd
import streamlit as st
from mysql.connector import Error

from modules.auth.session import require_user
from modules.courses.course_status_service import (
    ARCHIVE_EXPLANATION_REQUIRED, ARCHIVE_REASONS, RESTORE_EXPLANATION_REQUIRED, RESTORE_REASONS,
    change_course_status, get_course_activity)
from modules.courses.courses_service import (
    add_course, delete_course, get_course_assignments, get_courses, update_course)
from utils.display import (
    PRIORITY_COLORS, course_color, form_version, save_message, show_banner, show_database_error,
    show_errors, show_saved_message)

# Cell styles for the Status column of the assignments table.
STATUS_STYLES = {
    'Not Started': 'background-color: #F0F1F3; color: #4B5563',
    'In Progress': 'background-color: #E8F1FC; color: #1D4ED8',
    'Completed': 'background-color: #E7F5EC; color: #15803D',
}


def render():
    """The whole page: totals, the form to add a course, then the courses in two tabs."""
    user_id = require_user()
    st.header('Courses')
    st.caption('Manage your courses, assignments and academic progress.')
    show_saved_message()

    try:
        courses = get_courses(user_id)
    except Error as error:
        show_database_error(error)
        return

    active = [course for course in courses if course['status'] == 'Active']
    archived = [course for course in courses if course['status'] == 'Archived']

    col1, col2, col3 = st.columns(3)
    col1.metric('Total Courses', len(courses))
    col2.metric('Active', len(active))
    col3.metric('Archived', len(archived))

    with st.expander('Add a New Course', expanded=not courses):
        course_form(user_id)

    search = st.text_input('Search Courses', key='course_search').strip().lower()
    active_tab, archived_tab = st.tabs([f'Active ({len(active)})', f'Archived ({len(archived)})'])
    with active_tab:
        show_courses(user_id, active, search, 'No active courses. Add a course to begin.')
    with archived_tab:
        show_courses(user_id, archived, search, 'No archived courses.')


def show_courses(user_id, courses, search, empty_message):
    """Show the courses whose name contains the search text."""
    matches = [course for course in courses if search in course['course_name'].lower()]
    if not matches:
        st.info('No matching courses.' if search else empty_message)
    for course in matches:
        show_course(user_id, course)


def show_course(user_id, course):
    """One course: its details and progress, then everything the student can do with it."""
    with st.container(border=True):
        st.markdown(f"<h3><span style='color: {course_color(course['color'])}'>&#9679;</span> "
                    f"{escape(course['course_name'])}</h3>", unsafe_allow_html=True)
        st.caption(f"Status: {course['status']}")
        if course['instructor']:
            st.text(f"Instructor: {course['instructor']}")
        if course['description']:
            st.text(course['description'])
        st.caption(f"Start: {course['start_date'] or 'Not specified'} | "
                   f"End: {course['end_date'] or 'Not specified'}")

        col1, col2, col3 = st.columns(3)
        col1.metric('Assignments', course['total_assignments'])
        col2.metric('Completed', course['completed_assignments'])
        col3.metric('Pending', course['pending_assignments'])
        st.progress(course['progress_percent'] / 100)
        st.caption(f"Course completion: {course['progress_percent']}%")

        with st.expander('View Assignments'):
            show_assignments(user_id, course['course_id'])
        if course['status'] == 'Active':
            with st.expander('Edit Course'):
                course_form(user_id, course)
            with st.expander('Archive Course'):
                status_form(user_id, course, 'Archive')
        else:
            st.caption(f"Archived (UTC): {course['archived_at']}")
            with st.expander('Restore Course'):
                status_form(user_id, course, 'Restore')
        with st.expander('Course Activity'):
            show_activity(user_id, course['course_id'])

        # Only an empty course can be deleted (BR-011).
        if course['total_assignments'] == 0:
            with st.expander('Delete Course'):
                delete_form(user_id, course['course_id'])


def course_form(user_id, course=None):
    """The form to add a course, or to edit one if a course is given (FR-007, FR-009)."""
    editing = course is not None
    course = course or {}
    key = f"course_{course.get('course_id', 'new')}_{form_version()}"

    # Editing starts with the course's current details. Adding starts with a blank form.
    with st.form(key):
        name = st.text_input('Course Name *', course.get('course_name', ''), max_chars=100,
                             key=f'{key}_name')
        instructor = st.text_input('Instructor', course.get('instructor') or '', max_chars=100,
                                   key=f'{key}_instructor')
        description = st.text_area('Description', course.get('description') or '',
                                   key=f'{key}_description')
        col1, col2 = st.columns(2)
        start_date = col1.date_input('Start Date', course.get('start_date'), key=f'{key}_start')
        end_date = col2.date_input('End Date', course.get('end_date'), key=f'{key}_end')
        color = st.color_picker('Course Color', course.get('color') or '#2563EB', key=f'{key}_color')
        submitted = st.form_submit_button('Save Changes' if editing else 'Add Course')

    # Save the course. show_errors() shows a message if something isn't valid.
    if submitted:
        values = (name, instructor, description, start_date, end_date, color)
        with show_errors():
            if editing:
                update_course(user_id, course['course_id'], *values)
                save_message('Course updated successfully.')
            else:
                add_course(user_id, *values)
                save_message('Course added successfully.')


def show_assignments(user_id, course_id):
    """A table of the course's assignments (FR-011)."""
    try:
        assignments = get_course_assignments(user_id, course_id)
    except Error as error:
        show_database_error(error)
        return
    if not assignments:
        st.info('There are no assignments for this course.')
        return

    table = pd.DataFrame([{
        'Assignment': assignment['title'],
        'Type': assignment['assignment_type'],
        'Due Date': assignment['due_date'],
        'Estimated Hours': assignment['estimated_hours'],
        'Priority': assignment['priority'],
        'Status': assignment['status'],
    } for assignment in assignments])
    # Color the Status and Priority columns.
    styled_table = (table.style
                    .map(lambda status: STATUS_STYLES[status], subset=['Status'])
                    .map(lambda priority: f'color: {PRIORITY_COLORS[priority]}; font-weight: bold',
                         subset=['Priority'])
                    .format({'Estimated Hours': '{:g}'}))
    st.dataframe(styled_table, hide_index=True)


def status_form(user_id, course, action):
    """Archive or restore a course. The action is 'Archive' or 'Restore' (FR-012, BR-013)."""
    key = f"{action}_{course['course_id']}_{form_version()}"
    # The wording and the list of reasons depend on the action.
    if action == 'Archive':
        doing = 'archiving'
        reasons, explanation_required_for = ARCHIVE_REASONS, ARCHIVE_EXPLANATION_REQUIRED
        st.info('Archiving this course removes its assignments from your active workload and makes '
                'them read-only. Your assignments and progress are kept.')
        agreement = ('I understand that archiving this course will remove its assignments from my '
                     'active workload and make them read-only.')
        success = 'Course archived successfully.'
    else:
        doing = 'restoring'
        reasons, explanation_required_for = RESTORE_REASONS, RESTORE_EXPLANATION_REQUIRED
        st.warning('Deadlines and estimated hours will stay the same, and the assignments will count '
                   'toward your workload again. Review them after restoring the course.')
        agreement = ('I understand that restoring this course will return its assignments to my '
                     'active workload.')
        success = 'Course restored successfully. Please review assignment deadlines and workload.'

    # Ask for a reason. Some reasons also need an explanation.
    reason = st.selectbox(f'Reason for {doing} *', reasons, index=None,
                          placeholder=f'Select a reason for {doing}', key=f'{key}_reason')
    explanation_required = reason in explanation_required_for
    explanation = st.text_area(
        'Additional explanation *' if explanation_required else 'Additional explanation (optional)',
        placeholder='Provide additional information.', max_chars=2000, key=f'{key}_explanation')
    explanation_missing = explanation_required and not explanation.strip()
    if explanation_missing:
        st.caption('An explanation is required for the selected reason.')

    # A course with unfinished work can't be archived as completed.
    unfinished = reason == 'Course Completed' and course['pending_assignments'] > 0
    if unfinished:
        st.error(f"This course has {course['pending_assignments']} unfinished assignment(s). "
                 'Complete them first, or select another reason.')

    # The button only works once everything is filled in and the box is checked.
    agreed = st.checkbox(agreement, key=f'{key}_agreed')
    ready = reason is not None and agreed and not explanation_missing and not unfinished

    # The first button asks for confirmation. Changing any answer afterwards cancels it.
    answers = (reason, explanation, agreed)
    confirming_key = f'{key}_confirming'
    if not ready or st.session_state.get(confirming_key) != answers:
        if st.button(f'{action} Course', disabled=not ready, key=f'{key}_button'):
            st.session_state[confirming_key] = answers
            st.rerun()
        return

    # The second step: confirm or cancel.
    st.warning(f'Are you sure you want to {action.lower()} this course?')
    col1, col2 = st.columns(2)
    if col1.button('Cancel', key=f'{key}_cancel'):
        del st.session_state[confirming_key]
        st.rerun()
    if col2.button(f'Confirm {action}', type='primary', key=f'{key}_confirm'):
        with show_errors():
            change_course_status(user_id, course['course_id'], action, reason, explanation)
            save_message(success)


def show_activity(user_id, course_id):
    """The course's history: each time it was archived or restored."""
    try:
        events = get_course_activity(user_id, course_id)
    except Error as error:
        show_database_error(error)
        return
    if not events:
        st.info('No course activity has been recorded yet.')

    for event in events:
        with st.container(border=True):
            if event['event_type'] == 'Archive':
                show_banner('Archived', background='#F0F1F3', color='#4B5563')
            else:
                show_banner('Restored', background='#E7F5EC', color='#15803D')
            st.write('Reason:', event['reason'])
            st.caption('Explanation')
            st.text(event['explanation'] or 'Not provided')
            st.caption(f"Date (UTC): {event['event_at']:%b %d, %Y %H:%M:%S}")

            col1, col2, col3, col4 = st.columns(4)
            col1.metric('Assignments', event['total_assignments'])
            col2.metric('Completed', event['completed_assignments'])
            col3.metric('Pending', event['pending_assignments'])
            col4.metric('Progress', f"{event['completion_percentage']:g}%")
            st.caption('Academic progress at the time of this activity.')


def delete_form(user_id, course_id):
    """Delete an empty course after a confirmation (FR-010)."""
    st.warning('Deleting this course permanently removes the course record.')
    confirmed = st.checkbox('Confirm permanent deletion', key=f'delete_confirm_{course_id}')
    if st.button('Delete', key=f'delete_{course_id}', disabled=not confirmed):
        with show_errors():
            delete_course(user_id, course_id)
            save_message('Course deleted successfully.')
