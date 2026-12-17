"""Archives and restores courses, and keeps a history of each change.

Developer: Ana (Task #7). Requirements: FR-012, BR-001, BR-009, BR-013.
"""
from database.connection import connect, query

# The reasons a student can choose from, and the ones that also need a written explanation.
ARCHIVE_REASONS = (
    'Course Completed',
    'Course Postponed',
    'Course Canceled',
    'Student Withdrew',
    'Course Transferred or Replaced',
    'Personal Circumstances',
    'Other',
)
ARCHIVE_EXPLANATION_REQUIRED = (
    'Course Postponed',
    'Student Withdrew',
    'Course Transferred or Replaced',
    'Other',
)

RESTORE_REASONS = (
    'Course Resumed After Postponement',
    'Canceled Course Reinstated',
    'Student Re-enrolled',
    'Student Returned After Absence',
    'Course Archived by Mistake',
    'Additional Coursework Required',
    'Other',
)
RESTORE_EXPLANATION_REQUIRED = ('Other',)


def validate_status_request(event_type, reason, explanation):
    """Check the reason and explanation. Returns the explanation without extra spaces."""
    if event_type == 'Archive':
        reasons, explanation_required = ARCHIVE_REASONS, ARCHIVE_EXPLANATION_REQUIRED
    else:
        reasons, explanation_required = RESTORE_REASONS, RESTORE_EXPLANATION_REQUIRED

    explanation = explanation.strip()
    if reason not in reasons:
        raise ValueError('Select a valid reason.')
    if reason in explanation_required and not explanation:
        raise ValueError('An additional explanation is required for this reason.')
    if len(explanation) > 2000:
        raise ValueError('Explanation cannot exceed 2000 characters.')
    return explanation


def calculate_progress_snapshot(assignments):
    """Count a course's assignments and work out how much is complete (BR-009)."""
    total = len(assignments)
    completed = sum(assignment['status'] == 'Completed' for assignment in assignments)
    return {
        'total_assignments': total,
        'completed_assignments': completed,
        'pending_assignments': total - completed,
        'completion_percentage': round(100 * completed / total, 2) if total else 0,
    }


def change_course_status(user_id, course_id, event_type, reason, explanation=''):
    """Archive or restore a course and record it in the history.

    event_type is 'Archive' or 'Restore'. Assignments are never changed (BR-013).
    """
    explanation = validate_status_request(event_type, reason, explanation)
    old_status, new_status = (('Active', 'Archived') if event_type == 'Archive'
                              else ('Archived', 'Active'))

    # Use a separate connection, so that changes 1 and 2 below are saved together or not at all.
    connection = connect()
    try:
        cursor = connection.cursor(dictionary=True)

        # Check that the course belongs to the student and can be archived or restored.
        # FOR UPDATE stops anything else from changing these rows until we finish.
        cursor.execute('SELECT status FROM courses WHERE course_id = %s AND user_id = %s FOR UPDATE',
                       (course_id, user_id))
        course = cursor.fetchone()
        if not course:
            raise ValueError('Course not found.')
        if course['status'] != old_status:
            raise ValueError(f"This course is already {course['status'].lower()}.")

        # Count the finished and unfinished assignments.
        cursor.execute('SELECT status FROM assignments WHERE course_id = %s FOR UPDATE', (course_id,))
        progress = calculate_progress_snapshot(cursor.fetchall())
        if reason == 'Course Completed' and progress['pending_assignments'] > 0:
            raise ValueError('This course has unfinished assignments. Complete them first, '
                             'or select another reason.')

        # Change 1: the course's status.
        cursor.execute('''
            UPDATE courses
            SET status = %s,
                archived_at = IF(%s = 'Archived', UTC_TIMESTAMP(), NULL),
                updated_at = UTC_TIMESTAMP()
            WHERE course_id = %s''', (new_status, new_status, course_id))

        # Change 2: a new line in the history, with the reason and the progress so far.
        cursor.execute('''
            INSERT INTO course_status_history
                (course_id, event_type, reason, explanation, event_at, total_assignments,
                 completed_assignments, pending_assignments, completion_percentage)
            VALUES (%s, %s, %s, %s, UTC_TIMESTAMP(), %s, %s, %s, %s)''',
            (course_id, event_type, reason, explanation or None, progress['total_assignments'],
             progress['completed_assignments'], progress['pending_assignments'],
             progress['completion_percentage']))

        connection.commit()  # saves both changes
    finally:
        # Closing without a commit cancels any unsaved changes.
        connection.close()


def get_course_activity(user_id, course_id):
    """Every time this course was archived or restored, newest first."""
    return query('''
        SELECT h.*
        FROM course_status_history h
        JOIN courses c ON c.course_id = h.course_id
        WHERE c.user_id = %s AND h.course_id = %s
        ORDER BY h.event_at DESC, h.event_id DESC''', (user_id, course_id))
