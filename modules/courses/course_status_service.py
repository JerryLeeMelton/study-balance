
# StudyBalance - Course Archive and Restore Service
# Developer: Ana
# Task #7 - Course Management Enhancement
#
# Functional Requirement: FR-012
# Business Rules: BR-001, BR-009, BR-013
#
# Preserves Tim's existing database structure
# and shared database connection helper.
#
# Archive and restore operations are executed
# within a single database transaction.

from decimal import Decimal, ROUND_HALF_UP

from database.connection import connect, query


# -------------------------------------------
# 1. ARCHIVE REASONS
# -------------------------------------------

ARCHIVE_REASONS = (
    'Course Completed',
    'Course Postponed',
    'Course Canceled',
    'Student Withdrew',
    'Course Transferred or Replaced',
    'Personal Circumstances',
    'Other'
)


ARCHIVE_EXPLANATION_REQUIRED = (
    'Course Postponed',
    'Student Withdrew',
    'Course Transferred or Replaced',
    'Other'
)


# -------------------------------------------
# 2. RESTORATION REASONS
# -------------------------------------------

RESTORE_REASONS = (
    'Course Resumed After Postponement',
    'Canceled Course Reinstated',
    'Student Re-enrolled',
    'Student Returned After Absence',
    'Course Archived by Mistake',
    'Additional Coursework Required',
    'Other'
)


RESTORE_EXPLANATION_REQUIRED = (
    'Other',
)


# -------------------------------------------
# 3. VALIDATE ARCHIVE OR RESTORE REQUEST
# -------------------------------------------

def validate_status_request(
    event_type,
    reason,
    explanation,
    acknowledged,
    confirmed
):

    reason = (reason or '').strip()

    explanation = (
        explanation or ''
    ).strip()

    if event_type == 'Archive':

        valid_reasons = ARCHIVE_REASONS

        required_explanations = (
            ARCHIVE_EXPLANATION_REQUIRED
        )

    elif event_type == 'Restore':

        valid_reasons = RESTORE_REASONS

        required_explanations = (
            RESTORE_EXPLANATION_REQUIRED
        )

    else:

        raise ValueError(
            'Invalid course activity type.'
        )

    if reason not in valid_reasons:

        raise ValueError(
            'Select a valid reason.'
        )

    if (
        reason in required_explanations
        and not explanation
    ):

        raise ValueError(
            'An additional explanation '
            'is required for this reason.'
        )

    if len(explanation) > 2000:

        raise ValueError(
            'Explanation cannot exceed '
            '2000 characters.'
        )

    if acknowledged is not True:

        raise ValueError(
            'You must acknowledge the '
            'course status change.'
        )

    if confirmed is not True:

        raise ValueError(
            'Final confirmation is required.'
        )

    return reason, explanation


# -------------------------------------------
# 4. CALCULATE ACADEMIC PROGRESS
# BR-009
# -------------------------------------------

def calculate_progress_snapshot(
    assignment_rows
):

    total = len(assignment_rows)

    completed = sum(
        assignment['status'] == 'Completed'
        for assignment in assignment_rows
    )

    pending = total - completed

    if total == 0:

        percentage = Decimal('0.00')

    else:

        percentage = (
            Decimal(completed)
            * Decimal('100')
            / Decimal(total)
        ).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP
        )

    return {
        'total_assignments': total,
        'completed_assignments': completed,
        'pending_assignments': pending,
        'completion_percentage': percentage
    }


# -------------------------------------------
# 5. ARCHIVE OR RESTORE TRANSACTION
# FR-012, BR-001, BR-009, BR-013
# -------------------------------------------

def change_course_status(
    user_id,
    course_id,
    event_type,
    reason,
    explanation='',
    acknowledged=False,
    confirmed=False
):

    reason, explanation = (
        validate_status_request(
            event_type,
            reason,
            explanation,
            acknowledged,
            confirmed
        )
    )

    # Its own connection, so both changes below are saved together or not at all.
    connection = connect()

    cursor = None

    try:

        connection.start_transaction()

        cursor = connection.cursor(
            dictionary=True
        )

        # Verify ownership and lock course row.

        cursor.execute(
            '''SELECT course_id,
                      course_name,
                      status
               FROM courses
               WHERE course_id = %s
               AND user_id = %s
               FOR UPDATE''',
            (course_id, user_id)
        )

        course = cursor.fetchone()

        if not course:

            raise ValueError(
                'Course not found.'
            )

        # Validate current course status.

        if event_type == 'Archive':

            if course['status'] != 'Active':

                raise ValueError(
                    'This course is already archived.'
                )

            new_status = 'Archived'

        else:

            if course['status'] != 'Archived':

                raise ValueError(
                    'Only archived courses '
                    'can be restored.'
                )

            new_status = 'Active'

        # Retrieve and lock assignment records.
        # Assignment information is not modified.

        cursor.execute(
            '''SELECT assignment_id, status
               FROM assignments
               WHERE course_id = %s
               ORDER BY assignment_id
               FOR UPDATE''',
            (course_id,)
        )

        assignment_rows = cursor.fetchall()

        progress = calculate_progress_snapshot(
            assignment_rows
        )

        # Prevent unfinished courses from being
        # classified as completed.

        if (
            event_type == 'Archive'
            and reason == 'Course Completed'
            and progress['pending_assignments'] > 0
        ):

            raise ValueError(
                'This course contains unfinished '
                'assignments. Complete them before '
                'selecting Course Completed, or '
                'select another applicable reason.'
            )

        # Update existing course status.
        # Preserve all assignment information.

        cursor.execute(
            '''UPDATE courses
               SET status = %s,
                   archived_at = CASE
                       WHEN %s = 'Archived'
                       THEN UTC_TIMESTAMP()
                       ELSE NULL
                   END,
                   updated_at = UTC_TIMESTAMP()
               WHERE course_id = %s
               AND user_id = %s
               AND status = %s''',
            (
                new_status,
                new_status,
                course_id,
                user_id,
                course['status']
            )
        )

        if cursor.rowcount != 1:

            raise ValueError(
                'Course status could not be updated.'
            )

        # Record archive or restoration event.

        cursor.execute(
            '''INSERT INTO course_status_history (
                   course_id,
                   event_type,
                   reason,
                   explanation,
                   event_at,
                   total_assignments,
                   completed_assignments,
                   pending_assignments,
                   completion_percentage
               )
               VALUES (
                   %s, %s, %s, %s,
                   UTC_TIMESTAMP(),
                   %s, %s, %s, %s
               )''',
            (
                course_id,
                event_type,
                reason,
                explanation or None,
                progress['total_assignments'],
                progress['completed_assignments'],
                progress['pending_assignments'],
                progress['completion_percentage']
            )
        )

        event_id = cursor.lastrowid

        # Save both database operations together.

        connection.commit()

        return event_id

    except Exception:

        # Undo both operations if either fails.

        connection.rollback()

        raise

    finally:

        if cursor is not None:

            cursor.close()

        connection.close()


# -------------------------------------------
# 6. ARCHIVE COURSE
# FR-012, BR-001, BR-013
# -------------------------------------------

def archive_course_with_reason(
    user_id,
    course_id,
    reason,
    explanation='',
    acknowledged=False,
    confirmed=False
):

    return change_course_status(
        user_id=user_id,
        course_id=course_id,
        event_type='Archive',
        reason=reason,
        explanation=explanation,
        acknowledged=acknowledged,
        confirmed=confirmed
    )


# -------------------------------------------
# 7. RESTORE COURSE
# Course Management Enhancement
# -------------------------------------------

def restore_course(
    user_id,
    course_id,
    reason,
    explanation='',
    acknowledged=False,
    confirmed=False
):

    return change_course_status(
        user_id=user_id,
        course_id=course_id,
        event_type='Restore',
        reason=reason,
        explanation=explanation,
        acknowledged=acknowledged,
        confirmed=confirmed
    )


# -------------------------------------------
# 8. RETRIEVE COURSE ACTIVITY
# BR-001, BR-009, BR-013
#
# Reuses Tim's existing query helper.
# -------------------------------------------

def get_course_activity(
    user_id,
    course_id
):

    return query(
        '''SELECT
               h.event_id,
               h.course_id,
               h.event_type,
               h.reason,
               h.explanation,
               h.event_at,
               h.total_assignments,
               h.completed_assignments,
               h.pending_assignments,
               h.completion_percentage
           FROM course_status_history h
           JOIN courses c
               ON c.course_id = h.course_id
           WHERE c.user_id = %s
           AND h.course_id = %s
           ORDER BY
               h.event_at DESC,
               h.event_id DESC''',
        (user_id, course_id)
    )
