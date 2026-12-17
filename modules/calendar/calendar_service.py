"""Reads assignments for the Calendar page and works out which dates to show."""
from datetime import date, timedelta

from database.connection import query

# Every assignment with its course and type. Always filtered by user_id (BR-001).
SELECT_ASSIGNMENTS = '''
    SELECT a.*, c.course_name, c.color, t.name AS assignment_type
    FROM assignments a
    JOIN courses c ON c.course_id = a.course_id
    JOIN assignment_types t ON t.type_id = a.type_id
    WHERE c.user_id = %s'''


def month_bounds(year, month):
    """The first day of the month, and the first day of the next month."""
    return date(year, month, 1), date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)


def period_bounds(anchor, view):
    """The first day of the Month or Week containing a date, and the first day of the next one."""
    if view == 'Month':
        return month_bounds(anchor.year, anchor.month)
    monday = anchor - timedelta(days=anchor.weekday())
    return monday, monday + timedelta(days=7)


def previous_period(anchor, view):
    """The first day of the month or week before."""
    start = period_bounds(anchor, view)[0]
    return period_bounds(start - timedelta(days=1), view)[0]


def get_events(user_id, start, end, course_id=None):
    """Assignments due from start up to, but not including, end (FR-030, FR-033)."""
    sql = SELECT_ASSIGNMENTS + ' AND a.due_date >= %s AND a.due_date < %s'
    params = [user_id, start, end]
    # Only include one course if the student chose one.
    if course_id is not None:
        sql += ' AND c.course_id = %s'
        params.append(course_id)
    return query(sql + ' ORDER BY a.due_date, a.assignment_id', params)


def get_upcoming(user_id, today, course_id=None):
    """Unfinished assignments in active courses, due today or later (FR-032)."""
    sql = SELECT_ASSIGNMENTS + '''
        AND a.due_date >= %s AND a.status <> 'Completed' AND c.status = 'Active' '''
    params = [user_id, today]
    if course_id is not None:
        sql += ' AND c.course_id = %s'
        params.append(course_id)
    return query(sql + ' ORDER BY a.due_date, a.assignment_id', params)


def group_by_day(assignments):
    """Return {due date: [assignments due that day]}."""
    days = {}
    for assignment in assignments:
        days.setdefault(assignment['due_date'], []).append(assignment)
    return days
