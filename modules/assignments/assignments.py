
# StudyBalance - Assignments Frontend
# Developer: Ana
# Task #7
# Functional Requirements: FR-013 to FR-029
# Business Rules: BR-001 to BR-005,
# BR-007, BR-008, BR-010, BR-013

import logging

import streamlit as st

from mysql.connector import Error

from modules.courses.courses_service import (
    get_courses
)

from modules.assignments.assignments_service import (
    PRIORITIES,
    STATUSES,
    URGENCY_ORDER,
    get_assignment_types,
    get_active_courses,
    get_assignments,
    get_user_today,
    add_assignment,
    update_assignment,
    update_assignment_status,
    update_assignment_priority,
    delete_assignment
)


logger = logging.getLogger(__name__)


# -------------------------------------------
# 1. SUCCESS AND ERROR HANDLING
# -------------------------------------------

def show_success(user_id, message):

    st.session_state[
        f'assignments_message_{user_id}'
    ] = message

    revision_key = f'assignments_revision_{user_id}'

    st.session_state[revision_key] = (
        st.session_state.get(revision_key, 0) + 1
    )

    st.rerun()


def show_database_error():

    logger.exception(
        'Assignment database operation failed.'
    )

    st.error(
        'A database error occurred. Please refresh '
        'the page and verify the saved information.'
    )


# -------------------------------------------
# 2. ASSIGNMENT ADD AND EDIT FORM
# FR-013, FR-015, FR-017 to FR-021, FR-025
# BR-001 to BR-004, BR-007
# -------------------------------------------

def assignment_form(
    user_id,
    active_courses,
    assignment_types,
    today,
    assignment=None
):

    editing = assignment is not None

    assignment = assignment or {}

    if not active_courses:

        st.info(
            'Add an active course before '
            'creating an assignment.'
        )

        return

    if not assignment_types:

        st.warning(
            'No assignment types are available.'
        )

        return

    assignment_id = assignment.get(
        'assignment_id', 'new'
    )

    revision = st.session_state.get(
        f'assignments_revision_{user_id}', 0
    )

    prefix = (
        f'assignment_form_{user_id}_'
        f'{assignment_id}_{revision}'
    )

    course_names = {
        c['course_id']: c['course_name']
        for c in active_courses
    }

    type_names = {
        t['type_id']: t['name']
        for t in assignment_types
    }

    course_ids = list(course_names)

    type_ids = list(type_names)

    default_course = assignment.get(
        'course_id', course_ids[0]
    )

    default_type = assignment.get(
        'type_id', type_ids[0]
    )

    course_index = (
        course_ids.index(default_course)
        if default_course in course_ids
        else 0
    )

    type_index = (
        type_ids.index(default_type)
        if default_type in type_ids
        else 0
    )

    with st.form(prefix):

        title = st.text_input(
            'Assignment Title *',
            value=assignment.get('title') or '',
            max_chars=200,
            key=f'{prefix}_title'
        )

        col1, col2 = st.columns(2)

        with col1:

            course_id = st.selectbox(
                'Course *',
                options=course_ids,
                index=course_index,
                format_func=lambda x: course_names[x],
                key=f'{prefix}_course'
            )

        with col2:

            type_id = st.selectbox(
                'Assignment Type *',
                options=type_ids,
                index=type_index,
                format_func=lambda x: type_names[x],
                key=f'{prefix}_type'
            )

        description = st.text_area(
            'Description',
            value=assignment.get('description') or '',
            key=f'{prefix}_description'
        )

        col1, col2 = st.columns(2)

        with col1:

            due_date = st.date_input(
                'Due Date *',
                value=assignment.get('due_date', today),
                key=f'{prefix}_due'
            )

        with col2:

            estimated_hours = st.number_input(
                'Estimated Hours *',
                min_value=0.1,
                max_value=9999.9,
                value=float(
                    assignment.get(
                        'estimated_hours', 1.0
                    )
                ),
                step=0.1,
                format='%.1f',
                key=f'{prefix}_hours'
            )

        col1, col2 = st.columns(2)

        with col1:

            priority = st.selectbox(
                'Priority',
                options=PRIORITIES,
                index=PRIORITIES.index(
                    assignment.get(
                        'priority', 'Medium'
                    )
                ),
                key=f'{prefix}_priority'
            )

        with col2:

            status = st.selectbox(
                'Status',
                options=STATUSES,
                index=STATUSES.index(
                    assignment.get(
                        'status', 'Not Started'
                    )
                ),
                key=f'{prefix}_status'
            )

        notes = st.text_area(
            'Personal Notes',
            value=assignment.get('notes') or '',
            placeholder='Enter personal reminders or additional information.',
            key=f'{prefix}_notes'
        )

        submitted = st.form_submit_button(
            'Save Changes'
            if editing
            else 'Add Assignment'
        )

    if submitted:

        try:

            if editing:

                update_assignment(
                    user_id,
                    assignment_id,
                    course_id,
                    type_id,
                    title,
                    description,
                    due_date,
                    estimated_hours,
                    priority,
                    status,
                    notes
                )

                show_success(
                    user_id,
                    'Assignment updated successfully.'
                )

            else:

                add_assignment(
                    user_id,
                    course_id,
                    type_id,
                    title,
                    description,
                    due_date,
                    estimated_hours,
                    priority,
                    status,
                    notes
                )

                show_success(
                    user_id,
                    'Assignment added successfully.'
                )

        except ValueError as e:

            st.error(str(e))

        except Error:

            show_database_error()


# -------------------------------------------
# 3. QUICK STATUS UPDATE
# FR-021
# Supports BR-006 and BR-009
# -------------------------------------------

def status_action(user_id, assignment):

    assignment_id = assignment['assignment_id']

    revision = st.session_state.get(
        f'assignments_revision_{user_id}', 0
    )

    prefix = (
        f'status_{user_id}_'
        f'{assignment_id}_{revision}'
    )

    with st.expander('Change Status'):

        with st.form(prefix):

            status = st.selectbox(
                'New Status',
                options=STATUSES,
                index=STATUSES.index(
                    assignment['status']
                ),
                key=f'{prefix}_value'
            )

            submitted = st.form_submit_button(
                'Update Status'
            )

        if submitted:

            try:

                update_assignment_status(
                    user_id,
                    assignment_id,
                    status
                )

                show_success(
                    user_id,
                    'Assignment status updated.'
                )

            except ValueError as e:

                st.error(str(e))

            except Error:

                show_database_error()


# -------------------------------------------
# 4. QUICK PRIORITY UPDATE
# FR-019, FR-025, BR-007
# -------------------------------------------

def priority_action(user_id, assignment):

    assignment_id = assignment['assignment_id']

    revision = st.session_state.get(
        f'assignments_revision_{user_id}', 0
    )

    prefix = (
        f'priority_{user_id}_'
        f'{assignment_id}_{revision}'
    )

    with st.expander('Change Priority'):

        with st.form(prefix):

            priority = st.selectbox(
                'New Priority',
                options=PRIORITIES,
                index=PRIORITIES.index(
                    assignment['priority']
                ),
                key=f'{prefix}_value'
            )

            submitted = st.form_submit_button(
                'Update Priority'
            )

        if submitted:

            try:

                update_assignment_priority(
                    user_id,
                    assignment_id,
                    priority
                )

                show_success(
                    user_id,
                    'Assignment priority updated.'
                )

            except ValueError as e:

                st.error(str(e))

            except Error:

                show_database_error()


# -------------------------------------------
# 5. DELETE ASSIGNMENT
# FR-016, BR-001, BR-010
# -------------------------------------------

def delete_action(user_id, assignment):

    assignment_id = assignment['assignment_id']

    with st.expander('Delete Assignment'):

        st.warning(
            'Deleting an assignment is permanent.'
        )

        confirmed = st.checkbox(
            'I confirm that I want to delete '
            'this assignment.',
            key=(
                f'delete_assignment_confirm_'
                f'{user_id}_{assignment_id}'
            )
        )

        if st.button(
            'Delete Assignment',
            key=(
                f'delete_assignment_'
                f'{user_id}_{assignment_id}'
            ),
            disabled=not confirmed
        ):

            try:

                delete_assignment(
                    user_id,
                    assignment_id,
                    confirmed=confirmed
                )

                show_success(
                    user_id,
                    'Assignment deleted successfully.'
                )

            except ValueError as e:

                st.error(str(e))

            except Error:

                show_database_error()


# -------------------------------------------
# 6. DISPLAY ASSIGNMENT DETAILS
# FR-014, FR-026, FR-027
# BR-005, BR-008, BR-013
# -------------------------------------------

def show_assignment(
    user_id,
    assignment,
    active_courses,
    assignment_types,
    today
):

    urgency = assignment['urgency']

    with st.container(border=True):

        st.subheader(assignment['title'])

        st.caption(
            f"{assignment['course_name']} | "
            f"{assignment['assignment_type']}"
        )

        # Consistent urgency banners (FR-026, FR-027).
        urgency_styles = {
            'Overdue': ('Overdue - deadline has passed.', '#FDEBEC', '#B91C1C'),
            'Critical': ('Critical - due today.', '#FDEBEC', '#B91C1C'),
            'Urgent': ('Urgent - due in 1-2 days.', '#FFF0E0', '#C2410C'),
            'Upcoming': ('Upcoming - due in 3-7 days.', '#FFF8D6', '#856404'),
            'Normal': ('Normal - more than 7 days remaining.', '#E8F1FC', '#1D4ED8'),
            'Completed': ('Completed - assignment completed.', '#E7F5EC', '#15803D')
        }

        message, background, text_color = urgency_styles.get(
            urgency, ('Urgency unavailable.', '#F0F1F3', '#4B5563')
        )

        st.markdown(
            f'<div style="background-color: {background}; '
            f'color: {text_color}; padding: 12px 16px; '
            'border-radius: 6px; margin-bottom: 12px; font-weight: 500;">'
            f'{message}</div>',
            unsafe_allow_html=True
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            'Due Date',
            assignment['due_date'].strftime('%b %d, %Y')
        )

        col2.metric(
            'Estimated Hours',
            f"{assignment['estimated_hours']:.1f}"
        )

        # Manual priority is distinct from automatic urgency.
        priority_colors = {
            'High': '#B91C1C',
            'Medium': '#C2410C',
            'Low': '#15803D'
        }
        priority = assignment['priority']
        priority_color = priority_colors.get(priority, '#4B5563')
        priority_label = priority if priority in priority_colors else 'Unknown'

        with col3:
            st.caption('Priority')
            st.markdown(
                f'<div style="color: {priority_color}; '
                'font-size: 24px; font-weight: 500;">'
                f'{priority_label}</div>',
                unsafe_allow_html=True
            )

        status_colors = {
            'Not Started': 'gray',
            'In Progress': 'blue',
            'Completed': 'green'
        }
        status = assignment['status']
        status_color = status_colors.get(status, 'gray')
        status_label = status if status in status_colors else 'Unknown'
        st.markdown(f"**Status:** :{status_color}[{status_label}]")

        with st.expander('Assignment Details'):

            st.markdown('**Description**')
            st.text(assignment.get('description') or 'No description provided.')

            st.markdown('**Personal Notes**')
            st.text(assignment.get('notes') or 'No personal notes provided.')

            st.divider()

            created_at = assignment.get('created_at')
            updated_at = assignment.get('updated_at')
            completed_at = assignment.get('completed_at')

            detail_col1, detail_col2 = st.columns(2)

            with detail_col1:
                st.caption('Created on (UTC)')
                st.write(
                    created_at.strftime('%b %d, %Y %H:%M:%S')
                    if created_at else 'Not available'
                )

                st.caption('Completed on (UTC)')
                st.write(
                    completed_at.strftime('%b %d, %Y %H:%M:%S')
                    if completed_at else 'Not completed'
                )

            with detail_col2:
                st.caption('Last updated on (UTC)')
                st.write(
                    updated_at.strftime('%b %d, %Y %H:%M:%S')
                    if updated_at else 'Not available'
                )

                st.caption('Course Status')
                course_status = assignment.get('course_status')
                if course_status == 'Active':
                    st.markdown(':green[Active]')
                elif course_status == 'Archived':
                    st.markdown(':gray[Archived]')
                else:
                    st.write('Unknown')

        # Archived assignments remain read-only.

        if assignment['course_status'] == 'Archived':

            st.markdown(
                '<div style="background-color: #F0F1F3; color: #4B5563; '
                'padding: 12px 16px; border-radius: 6px; '
                'margin-bottom: 12px; font-weight: 500;">'
                'Archived course — assignments are read-only.</div>',
                unsafe_allow_html=True
            )

            return

        status_action(
            user_id,
            assignment
        )

        priority_action(
            user_id,
            assignment
        )

        with st.expander('Edit Assignment'):

            assignment_form(
                user_id,
                active_courses,
                assignment_types,
                today,
                assignment
            )

        delete_action(
            user_id,
            assignment
        )


# -------------------------------------------
# 7. ASSIGNMENTS PAGE
# FR-014, FR-022 to FR-024,
# FR-026 to FR-029
# -------------------------------------------

def _render_assignments(user_id):

    st.header('Assignments')

    st.caption(
        'Manage assignments, deadlines, '
        'priorities and academic progress.'
    )

    message = st.session_state.pop(
        f'assignments_message_{user_id}',
        None
    )

    if message:

        st.success(message)

    try:

        all_courses = get_courses(user_id)

        active_courses = get_active_courses(user_id)

        assignment_types = get_assignment_types()

        today = get_user_today(user_id)

        all_assignments = get_assignments(user_id)

    except ValueError as e:

        st.error(str(e))

        return

    except Error:

        show_database_error()

        return

    # Active-course assignment summary.

    total = len(all_assignments)

    completed = sum(
        a['status'] == 'Completed'
        for a in all_assignments
    )

    pending = total - completed

    remaining_hours = sum(
        float(a['estimated_hours'])
        for a in all_assignments
        if a['status'] != 'Completed'
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric('Total Assignments', total)

    col2.metric('Completed', completed)

    col3.metric('Pending', pending)

    col4.metric(
        'Remaining Hours',
        f'{remaining_hours:.1f}'
    )

    st.caption(
        'Summary includes active courses only.'
    )

    # Add assignment form.

    with st.expander(
        'Add a New Assignment',
        expanded=not all_assignments
    ):

        assignment_form(
            user_id,
            active_courses,
            assignment_types,
            today
        )

    # ---------------------------------------
    # SEARCH, FILTERS AND SORTING
    # FR-022, FR-023, FR-024, FR-028, FR-029
    # ---------------------------------------

    st.subheader('Search and Filter')

    search = st.text_input(
        'Search Assignments',
        placeholder='Search by assignment title',
        key=f'assignment_search_{user_id}'
    )

    include_archived = st.checkbox(
        'Include archived course assignments',
        key=f'assignment_archived_{user_id}'
    )

    visible_courses = (
        all_courses
        if include_archived
        else active_courses
    )

    course_names = {
        c['course_id']: c['course_name']
        for c in visible_courses
    }

    type_names = {
        t['type_id']: t['name']
        for t in assignment_types
    }

    col1, col2 = st.columns(2)

    with col1:

        course_filter = st.selectbox(
            'Course',
            options=[None] + list(course_names),
            format_func=lambda x: (
                'All Courses'
                if x is None
                else course_names[x]
            ),
            key=f'assignment_course_filter_{user_id}'
        )

        status_filter = st.selectbox(
            'Status',
            options=['All Statuses'] + list(STATUSES),
            key=f'assignment_status_filter_{user_id}'
        )

    with col2:

        type_filter = st.selectbox(
            'Assignment Type',
            options=[None] + list(type_names),
            format_func=lambda x: (
                'All Types'
                if x is None
                else type_names[x]
            ),
            key=f'assignment_type_filter_{user_id}'
        )

        priority_filter = st.selectbox(
            'Priority',
            options=['All Priorities'] + list(PRIORITIES),
            key=f'assignment_priority_filter_{user_id}'
        )

    col1, col2 = st.columns(2)

    with col1:

        due_from = st.date_input(
            'Due From',
            value=None,
            key=f'assignment_due_from_{user_id}'
        )

    with col2:

        due_to = st.date_input(
            'Due To',
            value=None,
            key=f'assignment_due_to_{user_id}'
        )

    col1, col2 = st.columns(2)

    with col1:

        urgency_filter = st.selectbox(
            'Urgency',
            options=['All Urgencies'] + list(URGENCY_ORDER),
            key=f'assignment_urgency_filter_{user_id}'
        )

    with col2:

        sort_by = st.selectbox(
            'Sort By',
            options=[
                'Recommended',
                'Due Date',
                'Priority',
                'Title',
                'Course',
                'Status'
            ],
            key=f'assignment_sort_{user_id}'
        )

    if due_from and due_to and due_from > due_to:

        st.error(
            'Due From cannot be later than Due To.'
        )

        return

    # The backend handles its supported sorting.
    # Course and status sorting are applied below.

    backend_sort = (
        'Recommended'
        if sort_by in ('Course', 'Status')
        else sort_by
    )

    try:

        assignments = get_assignments(
            user_id=user_id,
            course_id=course_filter,
            status=(
                None
                if status_filter == 'All Statuses'
                else status_filter
            ),
            type_id=type_filter,
            priority=(
                None
                if priority_filter == 'All Priorities'
                else priority_filter
            ),
            search=search,
            sort_by=backend_sort,
            include_archived=include_archived,
            due_from=due_from,
            due_to=due_to,
            urgency=(
                None
                if urgency_filter == 'All Urgencies'
                else urgency_filter
            )
        )

    except ValueError as e:

        st.error(str(e))

        return

    except Error:

        show_database_error()

        return

    if sort_by == 'Course':

        assignments.sort(
            key=lambda a: (
                a['course_name'].lower(),
                a['due_date'],
                a['assignment_id']
            )
        )

    elif sort_by == 'Status':

        status_order = {
            'Not Started': 0,
            'In Progress': 1,
            'Completed': 2
        }

        assignments.sort(
            key=lambda a: (
                status_order[a['status']],
                a['due_date'],
                a['assignment_id']
            )
        )

    # ---------------------------------------
    # EMPTY STATES AND ASSIGNMENT RESULTS
    # FR-014, FR-022
    # ---------------------------------------

    st.divider()

    st.subheader(
        f'Assignments ({len(assignments)})'
    )

    if not assignments:

        if not all_courses:

            st.info(
                'You have no courses yet. Add a '
                'course before creating assignments.'
            )

        elif not all_assignments and not include_archived:

            st.info(
                'No active assignments. Add an '
                'assignment or include archived courses.'
            )

        else:

            st.info(
                'No assignments match your '
                'current filters.'
            )

        return

    for assignment in assignments:

        show_assignment(
            user_id,
            assignment,
            active_courses,
            assignment_types,
            today
        )


# -------------------------------------------
# 8. MAIN APPLICATION ENTRY POINT
# Compatible with Tim's application router.
# BR-001
# -------------------------------------------

def render():

    from modules.auth.session import require_user

    user_id = require_user()

    _render_assignments(user_id)
