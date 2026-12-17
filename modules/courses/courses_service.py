
# StudyBalance - Course Management
# Developer: Ana
# Task #7
# Functional Requirements: FR-007 to FR-012
# Business Rules: BR-001, BR-009, BR-011, BR-013

import re
from datetime import date, datetime

from database.connection import query
from modules.courses.course_status_service import (
    archive_course_with_reason,
    restore_course,
    get_course_activity
)

# -------------------------------------------
# 1. VIEW COURSES
# FR-008, BR-001
# -------------------------------------------

def get_courses(user_id):

    return query(
        '''SELECT *
           FROM courses
           WHERE user_id = %s
           ORDER BY course_name''',
        (user_id,)
    )


# -------------------------------------------
# 2. VALIDATE COURSE INFORMATION
# FR-007, FR-009
# -------------------------------------------

def validate_course(name, instructor, description,
                    start_date, end_date, color):

    name = (name or '').strip()
    instructor = (instructor or '').strip()
    description = (description or '').strip()

    if not name or len(name) > 100:
        raise ValueError(
            'Enter a course name (1-100 characters).'
        )

    if len(instructor) > 100:
        raise ValueError(
            'Instructor must not exceed 100 characters.'
        )

    for value in (start_date, end_date):
        if value is not None:
            if not isinstance(value, date) or isinstance(value, datetime):
                raise ValueError('Invalid course date.')

    if start_date and end_date:
        if end_date < start_date:
            raise ValueError(
                'End date cannot be before start date.'
            )

    if not isinstance(color, str) or not re.fullmatch(
        r'#[0-9a-fA-F]{6}', color
    ):
        raise ValueError('Invalid course color.')

    return (
        name, instructor, description,
        start_date, end_date, color
    )


# -------------------------------------------
# 3. ADD COURSE
# FR-007, BR-001
# -------------------------------------------

def add_course(user_id, name, instructor,
               description, start_date,
               end_date, color):

    values = validate_course(
        name, instructor, description,
        start_date, end_date, color
    )

    existing = query(
        '''SELECT course_id
           FROM courses
           WHERE user_id = %s
           AND course_name = %s''',
        (user_id, values[0])
    )

    if existing:
        raise ValueError(
            'A course with this name already exists.'
        )

    return query(
        '''INSERT INTO courses
           (user_id, course_name, instructor,
            description, start_date, end_date,
            color, status, created_at, updated_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s,
                   'Active',
                   UTC_TIMESTAMP(),
                   UTC_TIMESTAMP())''',
        (user_id, *values),
        write=True
    )


# -------------------------------------------
# 4. EDIT COURSE
# FR-009, BR-001
# -------------------------------------------

def update_course(user_id, course_id, name,
                  instructor, description,
                  start_date, end_date, color):

    values = validate_course(
        name, instructor, description,
        start_date, end_date, color
    )

    existing = query(
        '''SELECT course_id
           FROM courses
           WHERE course_id = %s
           AND user_id = %s''',
        (course_id, user_id)
    )

    if not existing:
        raise ValueError('Course not found.')

    duplicate = query(
        '''SELECT course_id
           FROM courses
           WHERE user_id = %s
           AND course_name = %s
           AND course_id <> %s''',
        (user_id, values[0], course_id)
    )

    if duplicate:
        raise ValueError(
            'A course with this name already exists.'
        )

    query(
        '''UPDATE courses
           SET course_name = %s,
               instructor = %s,
               description = %s,
               start_date = %s,
               end_date = %s,
               color = %s,
               updated_at = UTC_TIMESTAMP()
           WHERE course_id = %s
           AND user_id = %s''',
        (*values, course_id, user_id),
        write=True
    )

    # Verify that the requested values were saved.
    rows = query(
        '''SELECT course_name, instructor, description,
                  start_date, end_date, color
           FROM courses
           WHERE course_id = %s
           AND user_id = %s''',
        (course_id, user_id)
    )

    fields = (
        'course_name', 'instructor', 'description',
        'start_date', 'end_date', 'color'
    )

    if not rows or tuple(
        rows[0][field] for field in fields
    ) != values:
        raise ValueError('Course update could not be verified.')


# -------------------------------------------
# 5. COURSE PROGRESS
# BR-001, BR-009, BR-013
# Calculates total, completed, pending
# assignments and completion percentage.
# Verify compatibility with Jerry's shared
# database views during team integration.
# -------------------------------------------

def get_course_progress(user_id):

    return query(
        '''SELECT c.course_id,
                  c.course_name,
                  c.status,
                  c.color,
                  COUNT(a.assignment_id)
                      AS total_assignments,
                  SUM(CASE
                      WHEN a.status = 'Completed'
                      THEN 1 ELSE 0 END)
                      AS completed_assignments,
                  SUM(CASE
                      WHEN a.assignment_id IS NOT NULL
                      AND a.status <> 'Completed'
                      THEN 1 ELSE 0 END)
                      AS pending_assignments,
                  CASE
                      WHEN COUNT(a.assignment_id) = 0
                      THEN 0
                      ELSE ROUND(
                          SUM(CASE
                              WHEN a.status = 'Completed'
                              THEN 1 ELSE 0 END)
                          * 100.0 / COUNT(a.assignment_id),
                          2
                      )
                  END AS completion_percentage
           FROM courses c
           LEFT JOIN assignments a
               ON a.course_id = c.course_id
           WHERE c.user_id = %s
           GROUP BY c.course_id,
                    c.course_name,
                    c.status,
                    c.color
           ORDER BY c.course_name''',
        (user_id,)
    )

# -------------------------------------------
# 6. VIEW ASSIGNMENTS FOR A COURSE
# FR-011, BR-001
# -------------------------------------------

def get_course_assignments(user_id, course_id):

    return query(
        '''SELECT a.*,
                  c.course_name,
                  t.name AS assignment_type
           FROM assignments a
           JOIN courses c
               ON c.course_id = a.course_id
           JOIN assignment_types t
               ON t.type_id = a.type_id
           WHERE c.user_id = %s
           AND c.course_id = %s
           ORDER BY a.due_date, a.assignment_id''',
        (user_id, course_id)
    )


# -------------------------------------------
# 7. ARCHIVE COURSE
# FR-012, BR-001, BR-013
#
# Enhanced archive functionality delegates
# to the dedicated course status service.
#
# Requires a valid reason, explanation
# where applicable, acknowledgment and
# final confirmation.
#
# Course status and activity records are
# saved together in one database transaction.
# -------------------------------------------

def archive_course(
    user_id,
    course_id,
    reason='',
    explanation='',
    acknowledged=False,
    confirmed=False
):

    return archive_course_with_reason(
        user_id=user_id,
        course_id=course_id,
        reason=reason,
        explanation=explanation,
        acknowledged=acknowledged,
        confirmed=confirmed
    )


# -------------------------------------------
# 8. DELETE EMPTY COURSE
# FR-010, BR-001, BR-011
# -------------------------------------------

def delete_course(user_id, course_id):

    rows = query(
        '''SELECT course_id
           FROM courses
           WHERE course_id = %s
           AND user_id = %s''',
        (course_id, user_id)
    )

    if not rows:
        raise ValueError('Course not found.')

    assignments = get_course_assignments(
        user_id, course_id
    )

    if assignments:
        raise ValueError(
            'A course containing assignments cannot be deleted.'
        )

    query(
        '''DELETE FROM courses
           WHERE course_id = %s
           AND user_id = %s
           AND NOT EXISTS (
               SELECT 1
               FROM assignments
               WHERE assignments.course_id =
                     courses.course_id
           )''',
        (course_id, user_id),
        write=True
    )

    remaining = query(
        '''SELECT course_id
           FROM courses
           WHERE course_id = %s
           AND user_id = %s''',
        (course_id, user_id)
    )

    if remaining:
        raise ValueError('Course could not be deleted.')
