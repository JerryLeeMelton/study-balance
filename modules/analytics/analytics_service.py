"""Reads the figures for the Analytics page from the database views.

Each function returns plain Python data (dictionaries and lists), so the page
and the charts don't need any SQL. Every query filters by user_id, so students
only ever see their own data (FR-006, BR-001).

Views are queries saved in the database. These ones do the math for us. They are described
in database/README.md.
"""
from database.connection import query


def weekly_workload(user_id):
    """This week's workload totals: one dictionary from v_weekly_workload."""
    rows = query('SELECT * FROM v_weekly_workload WHERE user_id = %s', (user_id,))
    return rows[0] if rows else None


def hours_by_course(user_id):
    """This week's required hours for each active course, most hours first."""
    return query('''
        SELECT course_name, open_items, required_hours
        FROM v_weekly_workload_by_course
        WHERE user_id = %s
        ORDER BY required_hours DESC, course_name''', (user_id,))


def overall_progress(user_id):
    """Assignment totals by status: one dictionary from v_user_progress."""
    rows = query('SELECT * FROM v_user_progress WHERE user_id = %s', (user_id,))
    return rows[0] if rows else None


def course_progress(user_id):
    """Progress for every course, active courses first, then archived ones."""
    return query('''
        SELECT course_name, course_status, total_assignments, completed_assignments,
               overdue_assignments, progress_percent
        FROM v_course_progress
        WHERE user_id = %s
        ORDER BY course_status = 'Archived', course_name''', (user_id,))
