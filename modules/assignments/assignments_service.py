
# StudyBalance - Assignment Management
# Developer: Ana
# Task #7
# Functional Requirements: FR-013 to FR-029
# Business Rules: BR-001 to BR-005,
# BR-007, BR-008, BR-010
# Supports BR-006, BR-009 and BR-013

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from database.connection import query


# -------------------------------------------
# CONSTANTS
# FR-019, FR-021, FR-025
# -------------------------------------------

PRIORITIES = (
    'Low',
    'Medium',
    'High'
)

STATUSES = (
    'Not Started',
    'In Progress',
    'Completed'
)

PRIORITY_ORDER = {
    'High': 0,
    'Medium': 1,
    'Low': 2
}

URGENCY_ORDER = {
    'Overdue': 0,
    'Critical': 1,
    'Urgent': 2,
    'Upcoming': 3,
    'Normal': 4,
    'Completed': 5
}


# -------------------------------------------
# 1. GET ASSIGNMENT TYPES
# FR-013, FR-015
# -------------------------------------------

def get_assignment_types():

    return query(
        '''SELECT type_id, name
           FROM assignment_types
           ORDER BY type_id'''
    )


# -------------------------------------------
# 2. GET ACTIVE COURSES
# FR-017, BR-001, BR-002
# -------------------------------------------

def get_active_courses(user_id):

    return query(
        '''SELECT course_id, course_name, color
           FROM courses
           WHERE user_id = %s
           AND status = 'Active'
           ORDER BY course_name''',
        (user_id,)
    )


# -------------------------------------------
# 3. VERIFY COURSE OWNERSHIP
# FR-017, BR-001, BR-002
# -------------------------------------------

def validate_course_ownership(user_id, course_id):

    rows = query(
        '''SELECT course_id, status
           FROM courses
           WHERE user_id = %s
           AND course_id = %s''',
        (user_id, course_id)
    )

    if not rows:
        raise ValueError('Course not found.')

    if rows[0]['status'] != 'Active':
        raise ValueError(
            'Select an active course.'
        )


# -------------------------------------------
# 4. VALIDATE ASSIGNMENT INFORMATION
# FR-013, FR-015, FR-017 to FR-021
# BR-002, BR-003, BR-004, BR-007
# -------------------------------------------

def validate_assignment(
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
):

    title = (title or '').strip()
    description = (description or '').strip()
    notes = (notes or '').strip()

    if not title or len(title) > 200:
        raise ValueError(
            'Enter an assignment title '
            '(1-200 characters).'
        )

    if (
        not isinstance(due_date, date)
        or isinstance(due_date, datetime)
    ):
        raise ValueError(
            'A valid assignment deadline is required.'
        )

    try:

        hours = Decimal(str(estimated_hours))

    except (InvalidOperation, ValueError, TypeError):

        raise ValueError(
            'Enter a valid number of estimated hours.'
        )

    if (
        not hours.is_finite()
        or hours <= 0
        or hours > Decimal('9999.9')
    ):

        raise ValueError(
            'Estimated hours must be greater '
            'than zero and no more than 9999.9.'
        )

    if hours != hours.quantize(Decimal('0.1')):

        raise ValueError(
            'Estimated hours must have no more '
            'than one decimal place.'
        )

    if priority not in PRIORITIES:

        raise ValueError(
            'Select Low, Medium or High priority.'
        )

    if status not in STATUSES:

        raise ValueError(
            'Select a valid assignment status.'
        )

    validate_course_ownership(
        user_id,
        course_id
    )

    assignment_type = query(
        '''SELECT type_id
           FROM assignment_types
           WHERE type_id = %s''',
        (type_id,)
    )

    if not assignment_type:

        raise ValueError(
            'Select a valid assignment type.'
        )

    return (
        course_id,
        type_id,
        title,
        description,
        due_date,
        hours,
        priority,
        status,
        notes
    )


# -------------------------------------------
# 5. GET STUDENT'S LOCAL DATE
# FR-026, BR-005, BR-008
# -------------------------------------------

def get_user_today(user_id):

    rows = query(
        '''SELECT time_zone
           FROM users
           WHERE user_id = %s''',
        (user_id,)
    )

    if not rows:

        raise ValueError('User not found.')

    return datetime.now(
        ZoneInfo(rows[0]['time_zone'])
    ).date()


# -------------------------------------------
# 6. AUTOMATIC URGENCY CALCULATION
# FR-026, FR-027
# BR-005, BR-008
# Calculated at read time; not stored.
# Verify compatibility with shared SQL views
# during team integration.
# -------------------------------------------

def calculate_urgency(due_date, status, today):

    if status == 'Completed':

        return 'Completed'

    days_remaining = (
        due_date - today
    ).days

    if days_remaining < 0:

        return 'Overdue'

    elif days_remaining == 0:

        return 'Critical'

    elif days_remaining <= 2:

        return 'Urgent'

    elif days_remaining <= 7:

        return 'Upcoming'

    else:

        return 'Normal'


# -------------------------------------------
# 7. VIEW A SINGLE ASSIGNMENT
# FR-014, FR-015, BR-001
# -------------------------------------------

def get_assignment(user_id, assignment_id):

    rows = query(
        '''SELECT a.*,
                  c.course_name,
                  c.status AS course_status,
                  c.color AS course_color,
                  t.name AS assignment_type
           FROM assignments a
           JOIN courses c
               ON c.course_id = a.course_id
           JOIN assignment_types t
               ON t.type_id = a.type_id
           WHERE c.user_id = %s
           AND a.assignment_id = %s''',
        (user_id, assignment_id)
    )

    if not rows:

        return None

    return rows[0]


# -------------------------------------------
# 8. VIEW, SEARCH, FILTER AND SORT ASSIGNMENTS
# FR-014, FR-022 to FR-024,
# FR-026 to FR-029
# BR-001, BR-005, BR-008
# -------------------------------------------

def get_assignments(
    user_id,
    course_id=None,
    status=None,
    type_id=None,
    priority=None,
    search='',
    sort_by='Recommended',
    include_archived=False,
    due_from=None,
    due_to=None,
    urgency=None
):

    today = get_user_today(user_id)

    rows = query(
        '''SELECT a.*,
                  c.course_name,
                  c.status AS course_status,
                  c.color AS course_color,
                  t.name AS assignment_type
           FROM assignments a
           JOIN courses c
               ON c.course_id = a.course_id
           JOIN assignment_types t
               ON t.type_id = a.type_id
           WHERE c.user_id = %s''',
        (user_id,)
    )

    results = []

    search = (search or '').strip().lower()

    for row in rows:

        if (
            not include_archived
            and row['course_status'] == 'Archived'
        ):

            continue

        row['urgency'] = calculate_urgency(
            row['due_date'],
            row['status'],
            today
        )

        row['is_overdue'] = (
            row['urgency'] == 'Overdue'
        )

        row['days_remaining'] = (
            row['due_date'] - today
        ).days

        if (
            course_id is not None
            and row['course_id'] != course_id
        ):

            continue

        if status and row['status'] != status:

            continue

        if (
            type_id is not None
            and row['type_id'] != type_id
        ):

            continue

        if priority and row['priority'] != priority:

            continue

        if urgency and row['urgency'] != urgency:

            continue

        if search and search not in row['title'].lower():

            continue

        if due_from and row['due_date'] < due_from:

            continue

        if due_to and row['due_date'] > due_to:

            continue

        results.append(row)

    # FR-023, FR-028, FR-029
    # Recommended: urgency, priority, deadline.

    if sort_by == 'Recommended':

        results.sort(
            key=lambda row: (
                URGENCY_ORDER[row['urgency']],
                PRIORITY_ORDER[row['priority']],
                row['due_date'],
                row['assignment_id']
            )
        )

    elif sort_by == 'Due Date':

        results.sort(
            key=lambda row: (
                row['due_date'],
                row['assignment_id']
            )
        )

    elif sort_by == 'Priority':

        results.sort(
            key=lambda row: (
                PRIORITY_ORDER[row['priority']],
                row['due_date'],
                row['assignment_id']
            )
        )

    elif sort_by == 'Title':

        results.sort(
            key=lambda row: (
                row['title'].lower(),
                row['assignment_id']
            )
        )

    else:

        raise ValueError(
            'Select a valid assignment sort option.'
        )

    return results


# -------------------------------------------
# 9. ADD ASSIGNMENT
# FR-013, FR-017 to FR-021, FR-025
# BR-001 to BR-004, BR-007
# -------------------------------------------

def add_assignment(
    user_id,
    course_id,
    type_id,
    title,
    description,
    due_date,
    estimated_hours,
    priority='Medium',
    status='Not Started',
    notes=''
):

    values = validate_assignment(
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

    assignment_id = query(
        '''INSERT INTO assignments (
               course_id,
               type_id,
               title,
               description,
               due_date,
               estimated_hours,
               priority,
               status,
               notes,
               completed_at,
               created_at,
               updated_at
           )
           SELECT c.course_id,
                  %s, %s, %s, %s, %s,
                  %s, %s, %s,
                  CASE
                      WHEN %s = 'Completed'
                      THEN UTC_TIMESTAMP()
                      ELSE NULL
                  END,
                  UTC_TIMESTAMP(),
                  UTC_TIMESTAMP()
           FROM courses c
           WHERE c.course_id = %s
           AND c.user_id = %s
           AND c.status = 'Active' ''',
        (
            *values[1:],
            status,
            course_id,
            user_id
        ),
        write=True
    )

    if not assignment_id:

        raise ValueError(
            'Assignment could not be created.'
        )

    return assignment_id


# -------------------------------------------
# 10. EDIT ASSIGNMENT
# FR-015, FR-017 to FR-021, FR-025
# BR-001 to BR-004, BR-007
# -------------------------------------------

def update_assignment(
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
    notes=''
):

    existing = get_assignment(
        user_id,
        assignment_id
    )

    if not existing:

        raise ValueError(
            'Assignment not found.'
        )

    if existing['course_status'] == 'Archived':

        raise ValueError(
            'Archived course assignments '
            'cannot be edited.'
        )

    values = validate_assignment(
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

    query(
        '''UPDATE assignments a
           JOIN courses old_course
               ON old_course.course_id = a.course_id
           JOIN courses new_course
               ON new_course.course_id = %s
           SET a.course_id = %s,
               a.type_id = %s,
               a.title = %s,
               a.description = %s,
               a.due_date = %s,
               a.estimated_hours = %s,
               a.priority = %s,
               a.completed_at = CASE
                   WHEN %s = 'Completed'
                   THEN COALESCE(
                       a.completed_at,
                       UTC_TIMESTAMP()
                   )
                   ELSE NULL
               END,
               a.status = %s,
               a.notes = %s,
               a.updated_at = UTC_TIMESTAMP()
           WHERE a.assignment_id = %s
           AND old_course.user_id = %s
           AND new_course.user_id = %s
           AND old_course.status = 'Active'
           AND new_course.status = 'Active' ''',
        (
            course_id,
            *values[:7],
            status,
            status,
            values[8],
            assignment_id,
            user_id,
            user_id
        ),
        write=True
    )


# -------------------------------------------
# 11. CHANGE ASSIGNMENT STATUS
# FR-021, BR-001
# Supports BR-006 and BR-009
# -------------------------------------------

def update_assignment_status(
    user_id,
    assignment_id,
    status
):

    if status not in STATUSES:

        raise ValueError(
            'Select a valid assignment status.'
        )

    existing = get_assignment(
        user_id,
        assignment_id
    )

    if not existing:

        raise ValueError(
            'Assignment not found.'
        )

    if existing['course_status'] == 'Archived':

        raise ValueError(
            'Archived course assignments '
            'cannot be edited.'
        )

    query(
        '''UPDATE assignments a
           JOIN courses c
               ON c.course_id = a.course_id
           SET a.completed_at = CASE
                   WHEN %s = 'Completed'
                   THEN COALESCE(
                       a.completed_at,
                       UTC_TIMESTAMP()
                   )
                   ELSE NULL
               END,
               a.status = %s,
               a.updated_at = UTC_TIMESTAMP()
           WHERE a.assignment_id = %s
           AND c.user_id = %s
           AND c.status = 'Active' ''',
        (
            status,
            status,
            assignment_id,
            user_id
        ),
        write=True
    )

    updated = get_assignment(
        user_id,
        assignment_id
    )

    if (
        not updated
        or updated['status'] != status
        or (
            (updated['completed_at'] is not None)
            != (status == 'Completed')
        )
    ):

        raise ValueError(
            'Assignment status update '
            'could not be verified.'
        )


# -------------------------------------------
# 12. CHANGE ASSIGNMENT PRIORITY
# FR-019, FR-025, BR-001, BR-007
# -------------------------------------------

def update_assignment_priority(
    user_id,
    assignment_id,
    priority
):

    if priority not in PRIORITIES:

        raise ValueError(
            'Select Low, Medium or High priority.'
        )

    existing = get_assignment(
        user_id,
        assignment_id
    )

    if not existing:

        raise ValueError(
            'Assignment not found.'
        )

    if existing['course_status'] == 'Archived':

        raise ValueError(
            'Archived course assignments '
            'cannot be edited.'
        )

    query(
        '''UPDATE assignments a
           JOIN courses c
               ON c.course_id = a.course_id
           SET a.priority = %s,
               a.updated_at = UTC_TIMESTAMP()
           WHERE a.assignment_id = %s
           AND c.user_id = %s
           AND c.status = 'Active' ''',
        (
            priority,
            assignment_id,
            user_id
        ),
        write=True
    )

    updated = get_assignment(
        user_id,
        assignment_id
    )

    if (
        not updated
        or updated['priority'] != priority
    ):

        raise ValueError(
            'Assignment priority update '
            'could not be verified.'
        )


# -------------------------------------------
# 13. DELETE ASSIGNMENT
# FR-016, BR-001, BR-010
# Preserve archived course history - BR-013
# -------------------------------------------

def delete_assignment(
    user_id,
    assignment_id,
    confirmed=False
):

    existing = get_assignment(
        user_id,
        assignment_id
    )

    if not existing:

        raise ValueError(
            'Assignment not found.'
        )

    if confirmed is not True:

        raise ValueError(
            'Assignment deletion requires confirmation.'
        )

    if existing['course_status'] == 'Archived':

        raise ValueError(
            'Archived course assignments '
            'cannot be deleted.'
        )

    query(
        '''DELETE a
           FROM assignments a
           JOIN courses c
               ON c.course_id = a.course_id
           WHERE a.assignment_id = %s
           AND c.user_id = %s
           AND c.status = 'Active' ''',
        (assignment_id, user_id),
        write=True
    )

    if get_assignment(user_id, assignment_id):

        raise ValueError(
            'Assignment could not be deleted.'
        )
