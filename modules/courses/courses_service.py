"""Reads and saves courses.

Developer: Ana (Task #7). Requirements: FR-007 to FR-011, BR-001, BR-009, BR-011.
Archiving and restoring (FR-012) are in course_status_service.py.
"""
import re
from datetime import date

from database.connection import query


def get_courses(user_id):
    """All of the student's courses, with the progress of each one (FR-008, FR-011)."""
    return query('''
        SELECT c.*, p.total_assignments, p.completed_assignments, p.pending_assignments,
               p.progress_percent
        FROM courses c
        JOIN v_course_progress p ON p.course_id = c.course_id
        WHERE c.user_id = %s
        ORDER BY c.course_name''', (user_id,))


def get_course_assignments(user_id, course_id):
    """The assignments in one course, soonest due date first (FR-011)."""
    return query('''
        SELECT a.*, t.name AS assignment_type
        FROM assignments a
        JOIN courses c ON c.course_id = a.course_id
        JOIN assignment_types t ON t.type_id = a.type_id
        WHERE c.user_id = %s AND c.course_id = %s
        ORDER BY a.due_date, a.assignment_id''', (user_id, course_id))


def validate_course(name, instructor, description, start_date, end_date, color):
    """Check the form values. Returns them ready to save, without extra spaces."""
    name, instructor, description = name.strip(), instructor.strip(), description.strip()
    if not name or len(name) > 100:
        raise ValueError('Enter a course name (1-100 characters).')
    if len(instructor) > 100:
        raise ValueError('Instructor must not exceed 100 characters.')
    for value in (start_date, end_date):
        if value is not None and type(value) is not date:
            raise ValueError('Invalid course date.')
    if start_date and end_date and end_date < start_date:
        raise ValueError('End date cannot be before start date.')
    # A color is a # and six letters or numbers, for example #2563EB.
    if not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
        raise ValueError('Invalid course color.')
    return name, instructor, description, start_date, end_date, color


def check_name_is_new(user_id, name, course_id=0):
    """Raise an error if another of the student's courses already has this name."""
    if query('SELECT 1 FROM courses WHERE user_id = %s AND course_name = %s AND course_id <> %s',
             (user_id, name, course_id)):
        raise ValueError('A course with this name already exists.')


def check_course_exists(user_id, course_id):
    """Raise an error if the course doesn't exist or belongs to someone else (BR-001)."""
    if not query('SELECT 1 FROM courses WHERE user_id = %s AND course_id = %s', (user_id, course_id)):
        raise ValueError('Course not found.')


def add_course(user_id, name, instructor, description, start_date, end_date, color):
    """Check the form values, then save a new course (FR-007)."""
    values = validate_course(name, instructor, description, start_date, end_date, color)
    check_name_is_new(user_id, values[0])
    query('''
        INSERT INTO courses (user_id, course_name, instructor, description, start_date, end_date,
                             color, created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, UTC_TIMESTAMP(), UTC_TIMESTAMP())''',
        (user_id, *values), write=True)


def update_course(user_id, course_id, name, instructor, description, start_date, end_date, color):
    """Check the form values, then save the changes to a course (FR-009)."""
    values = validate_course(name, instructor, description, start_date, end_date, color)
    check_course_exists(user_id, course_id)
    check_name_is_new(user_id, values[0], course_id)
    query('''
        UPDATE courses
        SET course_name = %s, instructor = %s, description = %s, start_date = %s, end_date = %s,
            color = %s, updated_at = UTC_TIMESTAMP()
        WHERE course_id = %s AND user_id = %s''', (*values, course_id, user_id), write=True)


def delete_course(user_id, course_id):
    """Delete a course that has no assignments (FR-010, BR-011)."""
    check_course_exists(user_id, course_id)
    if get_course_assignments(user_id, course_id):
        raise ValueError('A course containing assignments cannot be deleted.')
    query('DELETE FROM courses WHERE course_id = %s AND user_id = %s', (course_id, user_id), write=True)
