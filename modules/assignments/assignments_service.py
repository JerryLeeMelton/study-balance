"""Reads and saves assignments.

Developer: Ana (Task #7). Requirements: FR-013 to FR-029, BR-001 to BR-010.
"""
from datetime import date
from decimal import Decimal, InvalidOperation

from database.connection import query
from utils.dates import urgency

# The choices in the Priority and Status dropdowns.
PRIORITIES = ('Low', 'Medium', 'High')
STATUSES = ('Not Started', 'In Progress', 'Completed')

# Most pressing first, for sorting.
URGENCY_ORDER = ('Overdue', 'Critical', 'Urgent', 'Upcoming', 'Normal', 'Completed')
PRIORITY_ORDER = ('High', 'Medium', 'Low')

# What each "Sort By" choice compares. Ties go to the earliest due date.
SORT_KEYS = {
    'Recommended': lambda row: (URGENCY_ORDER.index(row['urgency']),
                                PRIORITY_ORDER.index(row['priority'])),
    'Due Date': lambda row: row['due_date'],
    'Priority': lambda row: PRIORITY_ORDER.index(row['priority']),
    'Title': lambda row: row['title'].lower(),
    'Course': lambda row: row['course_name'].lower(),
    'Status': lambda row: STATUSES.index(row['status']),
}

# Every assignment with its course and type. Always filtered by user_id (BR-001).
SELECT_ASSIGNMENTS = '''
    SELECT a.*, c.course_name, c.status AS course_status, t.name AS assignment_type
    FROM assignments a
    JOIN courses c ON c.course_id = a.course_id
    JOIN assignment_types t ON t.type_id = a.type_id
    WHERE c.user_id = %s'''


def get_assignment_types():
    """The list of assignment types, such as Homework and Quiz."""
    return query('SELECT type_id, name FROM assignment_types ORDER BY type_id')


def get_assignments(user_id, today):
    """All of the student's assignments with their urgency, soonest due date first."""
    rows = query(SELECT_ASSIGNMENTS + ' ORDER BY a.due_date, a.assignment_id', (user_id,))
    for row in rows:
        row['urgency'] = urgency(row['due_date'], row['status'], today)
    return rows


def filter_assignments(assignments, search='', due_from=None, due_to=None, **filters):
    """Keep the assignments that match every filter (FR-022, FR-024).

    Extra filters are column names, for example status='Completed'. None means "any".
    """
    search = search.strip().lower()
    return [row for row in assignments
            if search in row['title'].lower()
            and (due_from is None or row['due_date'] >= due_from)
            and (due_to is None or row['due_date'] <= due_to)
            and all(value is None or row[column] == value for column, value in filters.items())]


def get_editable_assignment(user_id, assignment_id):
    """Return one assignment. Raise an error if it isn't the student's, or is read-only."""
    rows = query(SELECT_ASSIGNMENTS + ' AND a.assignment_id = %s', (user_id, assignment_id))
    if not rows:
        raise ValueError('Assignment not found.')
    if rows[0]['course_status'] == 'Archived':
        raise ValueError('Assignments in an archived course cannot be changed.')
    return rows[0]


def validate_assignment(user_id, course_id, type_id, title, description, due_date,
                        estimated_hours, priority, status, notes):
    """Check the form values. Returns them ready to save, without extra spaces."""
    title = title.strip()
    if not title or len(title) > 200:
        raise ValueError('Enter an assignment title (1-200 characters).')
    if type(due_date) is not date:
        raise ValueError('A valid assignment deadline is required.')
    try:
        hours = Decimal(str(estimated_hours))
        valid_hours = 0 < hours <= Decimal('9999.9') and hours == round(hours, 1)
    except InvalidOperation:
        valid_hours = False
    if not valid_hours:
        raise ValueError('Estimated hours must be 0.1-9999.9, with no more than one decimal place.')
    if priority not in PRIORITIES:
        raise ValueError('Select Low, Medium or High priority.')
    if status not in STATUSES:
        raise ValueError('Select a valid assignment status.')
    # The course must be one of the student's own active courses, and the type must exist.
    if not query("SELECT 1 FROM courses WHERE user_id = %s AND course_id = %s AND status = 'Active'",
                 (user_id, course_id)):
        raise ValueError('Select an active course.')
    if not query('SELECT 1 FROM assignment_types WHERE type_id = %s', (type_id,)):
        raise ValueError('Select a valid assignment type.')
    return (course_id, type_id, title, description.strip(), due_date, hours, priority, status,
            notes.strip())


def add_assignment(user_id, course_id, type_id, title, description, due_date, estimated_hours,
                   priority, status, notes):
    """Check the form values, then save a new assignment (FR-013)."""
    values = validate_assignment(user_id, course_id, type_id, title, description, due_date,
                                 estimated_hours, priority, status, notes)
    query('''
        INSERT INTO assignments (course_id, type_id, title, description, due_date, estimated_hours,
                                 priority, status, notes, completed_at, created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s,
                IF(%s = 'Completed', UTC_TIMESTAMP(), NULL), UTC_TIMESTAMP(), UTC_TIMESTAMP())''',
        (*values, status), write=True)


def update_assignment(user_id, assignment_id, course_id, type_id, title, description, due_date,
                      estimated_hours, priority, status, notes):
    """Check the form values, then save the changes to an assignment (FR-015)."""
    get_editable_assignment(user_id, assignment_id)
    values = validate_assignment(user_id, course_id, type_id, title, description, due_date,
                                 estimated_hours, priority, status, notes)
    # completed_at is when the assignment was first marked Completed. It's cleared if the
    # assignment is reopened.
    query('''
        UPDATE assignments
        SET course_id = %s, type_id = %s, title = %s, description = %s, due_date = %s,
            estimated_hours = %s, priority = %s, status = %s, notes = %s,
            completed_at = IF(%s = 'Completed', COALESCE(completed_at, UTC_TIMESTAMP()), NULL),
            updated_at = UTC_TIMESTAMP()
        WHERE assignment_id = %s''', (*values, status, assignment_id), write=True)


def update_assignment_status(user_id, assignment_id, status):
    """Change only the status (FR-021)."""
    get_editable_assignment(user_id, assignment_id)
    if status not in STATUSES:
        raise ValueError('Select a valid assignment status.')
    query('''
        UPDATE assignments
        SET status = %s,
            completed_at = IF(%s = 'Completed', COALESCE(completed_at, UTC_TIMESTAMP()), NULL),
            updated_at = UTC_TIMESTAMP()
        WHERE assignment_id = %s''', (status, status, assignment_id), write=True)


def update_assignment_priority(user_id, assignment_id, priority):
    """Change only the priority (FR-025, BR-007)."""
    get_editable_assignment(user_id, assignment_id)
    if priority not in PRIORITIES:
        raise ValueError('Select Low, Medium or High priority.')
    query('UPDATE assignments SET priority = %s, updated_at = UTC_TIMESTAMP() WHERE assignment_id = %s',
          (priority, assignment_id), write=True)


def delete_assignment(user_id, assignment_id):
    """Delete an assignment. The page asks for confirmation first (FR-016, BR-010)."""
    get_editable_assignment(user_id, assignment_id)
    query('DELETE FROM assignments WHERE assignment_id = %s', (assignment_id,), write=True)
