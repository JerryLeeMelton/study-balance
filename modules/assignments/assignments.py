"""The Assignments page.

Developer: Ana (Task #7). Requirements: FR-013 to FR-029, BR-001 to BR-010, BR-013.
"""
import streamlit as st
from mysql.connector import Error

from modules.assignments.assignments_service import (
    PRIORITIES, SORT_KEYS, STATUSES, URGENCY_ORDER, add_assignment, delete_assignment,
    filter_assignments, get_assignment_types, get_assignments, update_assignment,
    update_assignment_priority, update_assignment_status)
from modules.auth.auth_service import get_profile
from modules.auth.session import logout, require_user
from modules.courses.courses_service import get_courses
from utils.dates import local_today
from utils.display import (
    PRIORITY_COLORS, form_version, save_message, show_banner, show_database_error, show_errors,
    show_saved_message)

# The banner for each urgency: (message, background color, text color).
URGENCY_BANNERS = {
    'Overdue': ('Overdue - deadline has passed.', '#FDEBEC', '#B91C1C'),
    'Critical': ('Critical - due today.', '#FDEBEC', '#B91C1C'),
    'Urgent': ('Urgent - due in 1-2 days.', '#FFF0E0', '#C2410C'),
    'Upcoming': ('Upcoming - due in 3-7 days.', '#FFF8D6', '#856404'),
    'Normal': ('Normal - more than 7 days remaining.', '#E8F1FC', '#1D4ED8'),
    'Completed': ('Completed - assignment completed.', '#E7F5EC', '#15803D'),
}
# The text color for each status.
STATUS_COLORS = {'Not Started': 'gray', 'In Progress': 'blue', 'Completed': 'green'}


def render():
    """The whole page: totals, the form to add an assignment, the filters, then the assignments."""
    user_id = require_user()
    st.header('Assignments')
    st.caption('Manage assignments, deadlines, priorities and academic progress.')
    show_saved_message()

    try:
        profile = get_profile(user_id)
        # Log out if the account no longer exists.
        if profile is None:
            logout()
        today = local_today(profile['time_zone'])
        courses = get_courses(user_id)
        types = {row['type_id']: row['name'] for row in get_assignment_types()}
        assignments = get_assignments(user_id, today)
    except Error as error:
        show_database_error(error)
        return

    # Dropdowns use these as {id: name}. Only active courses can get new assignments.
    all_courses = {course['course_id']: course['course_name'] for course in courses}
    active_courses = {course['course_id']: course['course_name'] for course in courses
                      if course['status'] == 'Active'}
    active_assignments = filter_assignments(assignments, course_status='Active')

    show_summary(active_assignments)
    with st.expander('Add a New Assignment', expanded=not active_assignments):
        assignment_form(user_id, active_courses, types, today)

    # Narrow down the list with the search box and filters.
    st.subheader('Search and Filter')
    search = st.text_input('Search Assignments', placeholder='Search by assignment title',
                           key='assignment_search')
    include_archived = st.checkbox('Include archived course assignments', key='assignment_archived')
    if not include_archived:
        assignments = active_assignments
    matches = show_filters(assignments, search, all_courses if include_archived else active_courses,
                           types)

    # Show the matching assignments, or explain why there are none.
    st.divider()
    st.subheader(f'Assignments ({len(matches)})')
    if not courses:
        st.info('You have no courses yet. Add a course before creating assignments.')
    elif not assignments and not include_archived:
        st.info('No active assignments. Add an assignment or include archived courses.')
    elif not matches:
        st.info('No assignments match your current filters.')
    for assignment in matches:
        show_assignment(user_id, assignment, active_courses, types, today)


def show_summary(assignments):
    """Totals across the student's active courses."""
    unfinished = [row for row in assignments if row['status'] != 'Completed']
    col1, col2, col3, col4 = st.columns(4)
    col1.metric('Total Assignments', len(assignments))
    col2.metric('Completed', len(assignments) - len(unfinished))
    col3.metric('Pending', len(unfinished))
    col4.metric('Remaining Hours', f"{sum(row['estimated_hours'] for row in unfinished):.1f}")
    st.caption('Summary includes active courses only.')


def show_filters(assignments, search, courses, types):
    """Show the filter and sort options. Returns the matching assignments, in order."""
    # In each filter, None stands for "All".
    courses = {None: 'All Courses', **courses}
    types = {None: 'All Types', **types}

    left, right = st.columns(2)
    course_id = left.selectbox('Course', list(courses), format_func=courses.get,
                               key='assignment_course_filter')
    type_id = right.selectbox('Assignment Type', list(types), format_func=types.get,
                              key='assignment_type_filter')
    status = left.selectbox('Status', [None, *STATUSES], key='assignment_status_filter',
                            format_func=lambda value: value or 'All Statuses')
    priority = right.selectbox('Priority', [None, *PRIORITIES], key='assignment_priority_filter',
                               format_func=lambda value: value or 'All Priorities')
    due_from = left.date_input('Due From', None, key='assignment_due_from')
    due_to = right.date_input('Due To', None, key='assignment_due_to')
    urgency = left.selectbox('Urgency', [None, *URGENCY_ORDER], key='assignment_urgency_filter',
                             format_func=lambda value: value or 'All Urgencies')
    sort_by = right.selectbox('Sort By', list(SORT_KEYS), key='assignment_sort')

    if due_from and due_to and due_from > due_to:
        st.error('Due From cannot be later than Due To.')
    matches = filter_assignments(assignments, search, due_from, due_to, course_id=course_id,
                                 type_id=type_id, status=status, priority=priority, urgency=urgency)
    return sorted(matches, key=SORT_KEYS[sort_by])


def show_assignment(user_id, assignment, active_courses, types, today):
    """One assignment: its details, then everything the student can do with it."""
    with st.container(border=True):
        st.subheader(assignment['title'])
        st.caption(f"{assignment['course_name']} | {assignment['assignment_type']}")
        show_banner(*URGENCY_BANNERS[assignment['urgency']])

        col1, col2, col3 = st.columns(3)
        col1.metric('Due Date', f"{assignment['due_date']:%b %d, %Y}")
        col2.metric('Estimated Hours', f"{assignment['estimated_hours']:.1f}")
        priority = assignment['priority']
        col3.caption('Priority')
        col3.markdown(f'<div style="color: {PRIORITY_COLORS[priority]}; font-size: 24px; '
                      f'font-weight: 500;">{priority}</div>', unsafe_allow_html=True)
        status = assignment['status']
        st.markdown(f'**Status:** :{STATUS_COLORS[status]}[{status}]')

        with st.expander('Assignment Details'):
            show_details(assignment)

        # Archived courses are read-only, so stop before the forms below.
        if assignment['course_status'] == 'Archived':
            show_banner('Archived course - assignments are read-only.', '#F0F1F3', '#4B5563')
            return
        with st.expander('Change Status'):
            status_form(user_id, assignment)
        with st.expander('Change Priority'):
            priority_form(user_id, assignment)
        with st.expander('Edit Assignment'):
            assignment_form(user_id, active_courses, types, today, assignment)
        with st.expander('Delete Assignment'):
            delete_form(user_id, assignment['assignment_id'])


def show_details(assignment):
    """The description, notes and dates of an assignment."""
    st.markdown('**Description**')
    st.text(assignment['description'] or 'No description provided.')
    st.markdown('**Personal Notes**')
    st.text(assignment['notes'] or 'No personal notes provided.')
    st.divider()

    # Show a date and time with a label above it.
    def show_time(column, label, time, if_empty=''):
        column.caption(f'{label} (UTC)')
        column.write(f'{time:%b %d, %Y %H:%M:%S}' if time else if_empty)

    left, right = st.columns(2)
    show_time(left, 'Created on', assignment['created_at'])
    show_time(right, 'Last updated on', assignment['updated_at'])
    show_time(left, 'Completed on', assignment['completed_at'], 'Not completed')
    right.caption('Course Status')
    right.markdown(':green[Active]' if assignment['course_status'] == 'Active' else ':gray[Archived]')


def assignment_form(user_id, courses, types, today, assignment=None):
    """The form to add an assignment, or to edit one if an assignment is given."""
    if not courses:
        st.info('Add an active course before creating an assignment.')
        return
    if not types:
        st.warning('No assignment types are available.')
        return

    # Editing starts with the assignment's current details. Adding starts with these defaults.
    editing = assignment is not None
    assignment = assignment or {
        'assignment_id': 'new', 'title': '', 'course_id': next(iter(courses)),
        'type_id': next(iter(types)), 'description': '', 'due_date': today, 'estimated_hours': 1.0,
        'priority': 'Medium', 'status': 'Not Started', 'notes': ''}
    key = f"assignment_{assignment['assignment_id']}_{form_version()}"

    with st.form(key):
        title = st.text_input('Assignment Title *', assignment['title'], max_chars=200,
                              key=f'{key}_title')
        left, right = st.columns(2)
        course_id = left.selectbox('Course *', list(courses), format_func=courses.get,
                                   index=list(courses).index(assignment['course_id']),
                                   key=f'{key}_course')
        type_id = right.selectbox('Assignment Type *', list(types), format_func=types.get,
                                  index=list(types).index(assignment['type_id']), key=f'{key}_type')
        description = st.text_area('Description', assignment['description'] or '',
                                   key=f'{key}_description')
        left, right = st.columns(2)
        due_date = left.date_input('Due Date *', assignment['due_date'], key=f'{key}_due')
        hours = right.number_input('Estimated Hours *', 0.1, 9999.9, assignment['estimated_hours'],
                                   step=0.1, format='%.1f', key=f'{key}_hours')
        priority = left.selectbox('Priority', PRIORITIES, key=f'{key}_priority',
                                  index=PRIORITIES.index(assignment['priority']))
        status = right.selectbox('Status', STATUSES, key=f'{key}_status',
                                 index=STATUSES.index(assignment['status']))
        notes = st.text_area('Personal Notes', assignment['notes'] or '', key=f'{key}_notes',
                             placeholder='Enter personal reminders or additional information.')
        submitted = st.form_submit_button('Save Changes' if editing else 'Add Assignment')

    # Save the assignment. show_errors() shows a message if something isn't valid.
    if submitted:
        values = (course_id, type_id, title, description, due_date, hours, priority, status, notes)
        with show_errors():
            if editing:
                update_assignment(user_id, assignment['assignment_id'], *values)
                save_message('Assignment updated successfully.')
            else:
                add_assignment(user_id, *values)
                save_message('Assignment added successfully.')


def status_form(user_id, assignment):
    """Change the status without opening the full form (FR-021)."""
    key = f"status_{assignment['assignment_id']}_{form_version()}"
    with st.form(key):
        status = st.selectbox('New Status', STATUSES, index=STATUSES.index(assignment['status']),
                              key=f'{key}_value')
        submitted = st.form_submit_button('Update Status')
    if submitted:
        with show_errors():
            update_assignment_status(user_id, assignment['assignment_id'], status)
            save_message('Assignment status updated.')


def priority_form(user_id, assignment):
    """Change the priority without opening the full form (FR-025, BR-007)."""
    key = f"priority_{assignment['assignment_id']}_{form_version()}"
    with st.form(key):
        priority = st.selectbox('New Priority', PRIORITIES,
                                index=PRIORITIES.index(assignment['priority']), key=f'{key}_value')
        submitted = st.form_submit_button('Update Priority')
    if submitted:
        with show_errors():
            update_assignment_priority(user_id, assignment['assignment_id'], priority)
            save_message('Assignment priority updated.')


def delete_form(user_id, assignment_id):
    """Delete an assignment after a confirmation (FR-016, BR-010)."""
    st.warning('Deleting an assignment is permanent.')
    confirmed = st.checkbox('I confirm that I want to delete this assignment.',
                            key=f'delete_assignment_confirm_{assignment_id}')
    if st.button('Delete Assignment', key=f'delete_assignment_{assignment_id}',
                 disabled=not confirmed):
        with show_errors():
            delete_assignment(user_id, assignment_id)
            save_message('Assignment deleted successfully.')
