
# StudyBalance - Course Management Frontend
# Developer: Ana
# Task #7
# Functional Requirements: FR-007 to FR-012
# Business Rules: BR-001, BR-009, BR-011, BR-013

import re
import logging

import streamlit as st
import pandas as pd
from mysql.connector import Error

from modules.courses.courses_service import (
    get_courses,
    add_course,
    update_course,
    get_course_progress,
    get_course_assignments,
    archive_course,
    delete_course
)
from modules.courses.courses_service import (
    restore_course,
    get_course_activity
)

from modules.courses.course_status_service import (
    ARCHIVE_REASONS,
    ARCHIVE_EXPLANATION_REQUIRED,
    RESTORE_REASONS,
    RESTORE_EXPLANATION_REQUIRED
)
logger = logging.getLogger(__name__)


# -------------------------------------------
# 1. DISPLAY OPERATION RESULTS
# -------------------------------------------

def show_success(user_id, message):

    st.session_state[f'courses_message_{user_id}'] = message
    st.rerun()


def show_database_error():

    logger.exception('Course database operation failed.')

    st.error(
        'A database error occurred. Please refresh '
        'the page and verify the saved information.'
    )


# -------------------------------------------
# 2. ADD / EDIT COURSE FORM
# FR-007, FR-009, BR-001
# -------------------------------------------

def course_form(user_id, course=None):

    editing = course is not None
    course = course or {}

    course_id = course.get('course_id', 'new')
    prefix = f'course_form_{user_id}_{course_id}'

    default_color = course.get('color') or '#2563EB'

    if not re.fullmatch(r'#[0-9a-fA-F]{6}', default_color):
        default_color = '#2563EB'

    with st.form(prefix, clear_on_submit=not editing):

        name = st.text_input(
            'Course Name *',
            value=course.get('course_name') or '',
            max_chars=100
        )

        instructor = st.text_input(
            'Instructor',
            value=course.get('instructor') or '',
            max_chars=100
        )

        description = st.text_area(
            'Description',
            value=course.get('description') or ''
        )

        col1, col2 = st.columns(2)

        with col1:

            start_date = st.date_input(
                'Start Date',
                value=course.get('start_date')
            )

        with col2:

            end_date = st.date_input(
                'End Date',
                value=course.get('end_date')
            )

        color = st.color_picker(
            'Course Color',
            value=default_color
        )

        submitted = st.form_submit_button(
            'Save Changes' if editing else 'Add Course'
        )

    if submitted:

        try:

            if editing:

                update_course(
                    user_id,
                    course_id,
                    name,
                    instructor,
                    description,
                    start_date,
                    end_date,
                    color
                )

                show_success(
                    user_id,
                    'Course updated successfully.'
                )

            else:

                add_course(
                    user_id,
                    name,
                    instructor,
                    description,
                    start_date,
                    end_date,
                    color
                )

                show_success(
                    user_id,
                    'Course added successfully.'
                )

        except ValueError as e:

            st.error(str(e))

        except Error:

            show_database_error()


# -------------------------------------------
# 3. VIEW COURSE ASSIGNMENTS
# FR-011, BR-001
# -------------------------------------------

def show_assignments(user_id, course_id):

    try:

        assignments = get_course_assignments(
            user_id,
            course_id
        )

        if not assignments:

            st.info(
                'There are no assignments for this course.'
            )

            return

        rows = []

        for assignment in assignments:

            rows.append({
                'Assignment': assignment['title'],
                'Type': assignment['assignment_type'],
                'Due Date': assignment['due_date'],
                'Estimated Hours': float(
                    assignment['estimated_hours']
                ),
                'Priority': assignment['priority'],
                'Status': assignment['status']
            })


        # Convert assignment records to a DataFrame.

        df = pd.DataFrame(rows)

        # Assignment status colors.

        status_colors = {
            'Not Started': (
                'background-color: #F0F1F3; '
                'color: #4B5563;'
            ),
            'In Progress': (
                'background-color: #E8F1FC; '
                'color: #1D4ED8;'
            ),
            'Completed': (
                'background-color: #E7F5EC; '
                'color: #15803D;'
            )
        }

        # Assignment priority colors.

        priority_colors = {
            'High': (
                'color: #B91C1C; '
                'font-weight: bold;'
            ),
            'Medium': (
                'color: #C2410C; '
                'font-weight: bold;'
            ),
            'Low': (
                'color: #15803D; '
                'font-weight: bold;'
            )
        }

        # Apply colors to Status and Priority only.

        styled_df = df.style.apply(
            lambda column: [
                status_colors.get(value, '')
                for value in column
            ],
            subset=['Status']
        ).apply(
            lambda column: [
                priority_colors.get(value, '')
                for value in column
            ],
            subset=['Priority']
        )

        st.dataframe(
            styled_df,
            hide_index=True,
            width="stretch"
        )


    except Error:

        show_database_error()



# -------------------------------------------
# 4. ARCHIVE COURSE AND RESTORE INTERFACE
# FR-012, BR-001, BR-009, BR-013
#
# Course status changes use the validated
# transaction service.
# -------------------------------------------

def course_status_action(
    user_id,
    course,
    progress,
    restoring=False
):

    course_id = course['course_id']

    action = 'Restore' if restoring else 'Archive'

    operation = 'restoring' if restoring else 'archiving'

    prefix = (
        f'course_status_{user_id}_'
        f'{course_id}_{action}'
    )

    confirmation_key = f'{prefix}_confirmation'

    revision_key = f'{prefix}_revision'

    revision = st.session_state.get(
        revision_key, 0
    )

    widget_prefix = f'{prefix}_{revision}'

    reasons = (
        RESTORE_REASONS
        if restoring
        else ARCHIVE_REASONS
    )

    required_explanations = (
        RESTORE_EXPLANATION_REQUIRED
        if restoring
        else ARCHIVE_EXPLANATION_REQUIRED
    )

    pending = int(
        progress.get(
            'pending_assignments', 0
        ) or 0
    )

    with st.expander(f'{action} Course'):

        # Explain the consequences of the action.

        if restoring:

            st.warning(
                '**Review assignment deadlines '
                'and workload**\n\n'
                'Existing deadlines and estimated '
                'hours will remain unchanged. '
                'Urgency and workload will be '
                'recalculated automatically. '
                'Please review and update your '
                'assignments as necessary to reflect '
                'your current circumstances.'
            )

        else:

            st.info(
                'Archiving this course will remove '
                'its assignments from your active '
                'workload and make them read-only. '
                'Assignment information and academic '
                'progress will be preserved.'
            )

        # Select the reason.

        reason = st.selectbox(
            f'Reason for {operation} *',
            options=reasons,
            index=None,
            placeholder=(
                f'Select a reason for {operation}'
            ),
            key=f'{widget_prefix}_reason'
        )

        # Require explanations for selected reasons.

        explanation_required = (
            reason in required_explanations
        )

        explanation_label = (
            'Additional explanation *'
            if explanation_required
            else 'Additional explanation (optional)'
        )

        explanation = st.text_area(
            explanation_label,
            placeholder=(
                'Provide additional information.'
            ),
            max_chars=2000,
            key=f'{widget_prefix}_explanation'
        )

        # Prevent incomplete courses from being
        # archived under Course Completed.

        blocked = (
            not restoring
            and reason == 'Course Completed'
            and pending > 0
        )

        if blocked:

            st.error(
                f'This course contains {pending} '
                'unfinished assignment(s). '
                'Complete them before selecting '
                'Course Completed, or select '
                'another applicable reason.'
            )

        if explanation_required and not explanation.strip():

            st.caption(
                'An explanation is required '
                'for the selected reason.'
            )

        # Require acknowledgment.

        acknowledgment_text = (
            'I understand that restoring this '
            'course will return its assignments '
            'to my active workload.'
            if restoring
            else
            'I understand that archiving this '
            'course will remove its assignments '
            'from my active workload and make '
            'them read-only.'
        )

        acknowledged = st.checkbox(
            acknowledgment_text,
            key=f'{widget_prefix}_acknowledged'
        )

        # Determine whether the request is valid.

        ready = (
            reason is not None
            and not blocked
            and acknowledged
            and (
                not explanation_required
                or bool(explanation.strip())
            )
        )

        # Save the exact details being confirmed.
        # Changing any input invalidates confirmation.

        request_details = (
            reason,
            explanation.strip(),
            acknowledged
        )

        saved_confirmation = (
            st.session_state.get(
                confirmation_key
            )
        )

        if saved_confirmation != request_details:

            st.session_state.pop(
                confirmation_key,
                None
            )

        confirmation_pending = (
            ready
            and st.session_state.get(
                confirmation_key
            ) == request_details
        )

        # Initial archive or restore button.

        if not confirmation_pending:

            if st.button(
                f'{action} Course',
                key=f'{widget_prefix}_request',
                disabled=not ready
            ):

                st.session_state[
                    confirmation_key
                ] = request_details

                st.rerun()

        else:

            # Final confirmation.

            st.warning(
                f"Confirm {operation} "
                f"{course['course_name']}?"
            )

            col1, col2 = st.columns(2)

            with col1:

                if st.button(
                    'Cancel',
                    key=f'{widget_prefix}_cancel'
                ):

                    st.session_state.pop(
                        confirmation_key,
                        None
                    )

                    st.rerun()

            with col2:

                confirmed = st.button(
                    f'Confirm {action}',
                    key=f'{widget_prefix}_confirm',
                    type='primary',
                    disabled=not ready
                )

            if confirmed:

                try:

                    if restoring:

                        restore_course(
                            user_id=user_id,
                            course_id=course_id,
                            reason=reason,
                            explanation=explanation,
                            acknowledged=acknowledged,
                            confirmed=True
                        )

                        message = (
                            'Course restored successfully. '
                            'Please review assignment '
                            'deadlines and workload.'
                        )

                    else:

                        archive_course(
                            user_id=user_id,
                            course_id=course_id,
                            reason=reason,
                            explanation=explanation,
                            acknowledged=acknowledged,
                            confirmed=True
                        )

                        message = (
                            'Course archived successfully.'
                        )

                    # Clear confirmation and reset
                    # controls for future operations.

                    st.session_state.pop(
                        confirmation_key,
                        None
                    )

                    st.session_state[
                        revision_key
                    ] = revision + 1

                    show_success(
                        user_id,
                        message
                    )

                except ValueError as e:

                    st.session_state.pop(
                        confirmation_key,
                        None
                    )

                    st.error(str(e))

                except Error:

                    st.session_state.pop(
                        confirmation_key,
                        None
                    )

                    show_database_error()


# -------------------------------------------
# ARCHIVE COURSE
# FR-012, BR-001, BR-013
# -------------------------------------------

def archive_action(
    user_id,
    course,
    progress
):

    course_status_action(
        user_id,
        course,
        progress,
        restoring=False
    )


# -------------------------------------------
# RESTORE COURSE
# Course Management Enhancement
# -------------------------------------------

def restore_action(
    user_id,
    course,
    progress
):

    course_status_action(
        user_id,
        course,
        progress,
        restoring=True
    )


# -------------------------------------------
# COURSE ACTIVITY
# BR-001, BR-009, BR-013
# -------------------------------------------

def show_course_activity(
    user_id,
    course_id
):

    with st.expander('Course Activity'):

        try:

            events = get_course_activity(
                user_id,
                course_id
            )

        except Error:

            show_database_error()

            return

        if not events:

            st.info(
                'No course activity has been '
                'recorded yet.'
            )

            return

        for event in events:

            event_name = (
                'Archived'
                if event['event_type'] == 'Archive'
                else 'Restored'
            )

            with st.container(border=True):

                if event['event_type'] == 'Archive':

                    activity_background = '#F0F1F3'
                    activity_color = '#4B5563'

                else:

                    activity_background = '#E7F5EC'
                    activity_color = '#15803D'

                st.markdown(
                    f"""
                    <div style="
                        background-color: {activity_background};
                        color: {activity_color};
                        padding: 12px 16px;
                        border-radius: 6px;
                        font-weight: 600;
                    ">
                        {event_name}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                st.write(
                    'Reason:',
                    event['reason']
                )

                st.caption('Explanation')

                st.text(
                    event['explanation']
                    or 'Not provided'
                )

                date_label = (
                    'Archived on'
                    if event['event_type'] == 'Archive'
                    else 'Restored on'
                )

                st.caption(
                    f"{date_label} (UTC): "
                    + event['event_at'].strftime(
                        '%b %d, %Y %H:%M:%S'
                    )
                )   

                col1, col2, col3, col4 = (
                    st.columns(4)
                )

                col1.metric(
                    'Assignments',
                    event['total_assignments']
                )

                col2.metric(
                    'Completed',
                    event['completed_assignments']
                )

                col3.metric(
                    'Pending',
                    event['pending_assignments']
                )

                col4.metric(
                    'Progress',
                    f"{event['completion_percentage']:.2f}%"
                )

                st.caption(
                    'Academic progress at the '
                    'time of this activity.'
                )


# -------------------------------------------
# 5. DELETE COURSE
# FR-010, BR-001, BR-011
# -------------------------------------------

def delete_action(user_id, course, total_assignments):

    course_id = course['course_id']

    with st.expander('Delete Course'):

        if total_assignments > 0:

            st.warning(
                'A course containing assignments '
                'cannot be deleted.'
            )

            return

        st.warning(
            'Deleting this course permanently '
            'removes the course record.'
        )

        confirmed = st.checkbox(
            'Confirm permanent deletion',
            key=f'delete_confirm_{user_id}_{course_id}'
        )

        if st.button(
            'Delete',
            key=f'delete_{user_id}_{course_id}',
            disabled=not confirmed
        ):

            try:

                delete_course(user_id, course_id)

                show_success(
                    user_id,
                    'Course deleted successfully.'
                )

            except ValueError as e:

                st.error(str(e))

            except Error:

                show_database_error()


# -------------------------------------------
# 6. DISPLAY COURSE INFORMATION AND PROGRESS
# FR-008, FR-011
# BR-001, BR-009, BR-013
# -------------------------------------------

def show_course(user_id, course, progress):

    course_id = course['course_id']

    total = int(
        progress['total_assignments'] or 0
    )

    completed = int(
        progress['completed_assignments'] or 0
    )

    pending = int(
        progress['pending_assignments'] or 0
    )

    percentage = float(
        progress['completion_percentage'] or 0
    )

    color = course.get('color') or '#2563EB'

    if not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
        color = '#2563EB'

    with st.container(border=True):

        st.markdown(
            f"<span style='color:{color};'>"
            "&#9679;</span>",
            unsafe_allow_html=True
        )

        st.subheader(course['course_name'])

        st.caption(
            f"Status: {course['status']}"
        )

        if course.get('instructor'):

            st.text(
                f"Instructor: {course['instructor']}"
            )

        if course.get('description'):

            st.text(course['description'])

        start = course.get('start_date')
        end = course.get('end_date')

        st.caption(
            f"Start: {start or 'Not specified'} | "
            f"End: {end or 'Not specified'}"
        )

        col1, col2, col3 = st.columns(3)

        col1.metric('Assignments', total)
        col2.metric('Completed', completed)
        col3.metric('Pending', pending)

        st.progress(
            max(0.0, min(percentage / 100, 1.0))
        )

        st.caption(
            f'Course completion: {percentage:.2f}%'
        )

        with st.expander('View Assignments'):

            show_assignments(user_id, course_id)

        if course['status'] == 'Active':

            with st.expander('Edit Course'):

                course_form(user_id, course)

            archive_action(user_id, course, progress)

        else:

            if course.get('archived_at'):

                st.caption(
                    f"Archived (UTC): "
                    f"{course['archived_at']}"
                )
        if course['status'] == 'Archived':

            restore_action(
                user_id,
                course,
                progress
            )

        show_course_activity(
            user_id,
            course['course_id']
        )
        delete_action(
            user_id,
            course,
            total
        )


# -------------------------------------------
# 7. COURSES PAGE CONTENT
# FR-007 to FR-012
# BR-001, BR-009, BR-011, BR-013
# -------------------------------------------

def _render_courses(user_id):

    st.header('Courses')

    st.caption(
        'Manage your courses, assignments '
        'and academic progress.'
    )

    message = st.session_state.pop(
        f'courses_message_{user_id}',
        None
    )

    if message:

        st.success(message)

    try:

        courses = get_courses(user_id)

        progress_records = get_course_progress(
            user_id
        )

    except Error:

        show_database_error()
        return

    progress_by_id = {
        row['course_id']: row
        for row in progress_records
    }

    active_courses = [
        course for course in courses
        if course['status'] == 'Active'
    ]

    archived_courses = [
        course for course in courses
        if course['status'] == 'Archived'
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric('Total Courses', len(courses))
    col2.metric('Active', len(active_courses))
    col3.metric('Archived', len(archived_courses))

    with st.expander(
        'Add a New Course',
        expanded=not courses
    ):

        course_form(user_id)

    search = st.text_input(
        'Search Courses',
        key=f'course_search_{user_id}'
    ).strip().lower()

    active_tab, archived_tab = st.tabs([
        f'Active ({len(active_courses)})',
        f'Archived ({len(archived_courses)})'
    ])

    for tab, course_list, empty_message in (
        (
            active_tab,
            active_courses,
            'No active courses. Add a course to begin.'
        ),
        (
            archived_tab,
            archived_courses,
            'No archived courses.'
        )
    ):

        with tab:

            filtered_courses = [
                course for course in course_list
                if search in course['course_name'].lower()
            ]

            if not filtered_courses:

                st.info(
                    'No matching courses.'
                    if search else empty_message
                )

            for course in filtered_courses:

                course_id = course['course_id']

                progress = progress_by_id.get(course_id)

                if progress is None:

                    st.warning(
                        'Course information has changed. '
                        'Refresh the page.'
                    )

                    continue

                show_course(
                    user_id,
                    course,
                    progress
                )


# -------------------------------------------
# 8. TEAM INTEGRATION ENTRY POINT
# BR-001 - Authenticated user access
# -------------------------------------------

def render():

    from modules.auth.session import require_user

    user_id = require_user()

    _render_courses(user_id)
