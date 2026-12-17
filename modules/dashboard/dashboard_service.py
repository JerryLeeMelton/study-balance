"""Reads the student's unfinished assignments for the Dashboard and sorts them into lists.

The totals on the Dashboard come from modules/analytics/analytics_service.py, so both
pages always show the same figures.
"""
from database.connection import query

# How many assignments to show under "Priority tasks".
PRIORITY_TASK_COUNT = 5


def get_unfinished_assignments(user_id):
    """Unfinished assignments in active courses, in the recommended order (FR-028)."""
    return query('''
        SELECT title, course_name, due_date, days_until_due, urgency
        FROM v_assignment_urgency
        WHERE user_id = %s AND course_status = 'Active'
        ORDER BY recommended_order''', (user_id,))


def get_priority_tasks(assignments):
    """The most pressing assignments, overdue ones included (FR-052)."""
    return assignments[:PRIORITY_TASK_COUNT]


def get_overdue(assignments):
    """Assignments past their due date (FR-051)."""
    return [row for row in assignments if row['days_until_due'] < 0]


def get_upcoming(assignments):
    """Assignments due in the next 7 days, soonest first (FR-050).

    That means today plus 6 more days, the same days that count toward the weekly workload.
    """
    upcoming = [row for row in assignments if 0 <= row['days_until_due'] <= 6]
    return sorted(upcoming, key=lambda row: row['days_until_due'])


def due_label(days_until_due):
    """Describe a due date in words, for example "2 days late", "Today" or "In 5 days"."""
    if days_until_due == -1:
        return '1 day late'
    if days_until_due < 0:
        return f'{-days_until_due} days late'
    if days_until_due == 0:
        return 'Today'
    if days_until_due == 1:
        return 'Tomorrow'
    return f'In {days_until_due} days'
