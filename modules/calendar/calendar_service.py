from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from database.connection import query

def local_today(zone):
    return datetime.now(ZoneInfo(zone)).date()

def urgency(due, status, today):
    if status == 'Completed': return 'Completed'
    days = (due-today).days
    if days < 0: return 'Overdue'
    if days == 0: return 'Critical'
    if days <= 2: return 'Urgent'
    if days <= 7: return 'Upcoming'
    return 'Normal'

def month_bounds(year, month):
    return date(year,month,1), date(year+1,1,1) if month == 12 else date(year,month+1,1)

def period_bounds(anchor, view):
    """Return inclusive start and exclusive end for the selected period."""
    if view == 'Month':
        return month_bounds(anchor.year, anchor.month)
    if view == 'Week':
        start = anchor - timedelta(days=anchor.weekday())
        return start, start + timedelta(days=7)
    raise ValueError('Unknown calendar view')


def move_period(anchor, view, direction):
    start, end = period_bounds(anchor, view)
    if direction == 1:
        return end
    if direction == -1:
        return period_bounds(start - timedelta(days=1), view)[0]
    raise ValueError('Direction must be -1 or 1')


def group_events(rows):
    by_day = {}
    for row in rows:
        by_day.setdefault(row['due_date'], []).append(row)
    return by_day


def courses(user_id):
    return query('SELECT course_id,course_name FROM courses WHERE user_id=%s ORDER BY course_name', (user_id,))

BASE = '''SELECT a.assignment_id,a.title,a.description,a.due_date,a.status,a.priority,a.estimated_hours,a.notes,
          c.course_name,c.color,c.course_id,t.name AS assignment_type
          FROM assignments a JOIN courses c ON c.course_id=a.course_id
          JOIN assignment_types t ON t.type_id=a.type_id WHERE c.user_id=%s'''

def events(user_id, year, month, course_id=None):
    start,end = month_bounds(year,month)
    return events_in_range(user_id, start, end, course_id)

def events_in_range(user_id, start, end, course_id=None):
    if start >= end:
        raise ValueError('End must be after start')
    sql = BASE + ' AND a.due_date >= %s AND a.due_date < %s'
    params = (user_id,start,end)
    if course_id is not None:
        sql += ' AND c.course_id=%s'; params += (course_id,)
    return query(sql+' ORDER BY a.due_date,a.assignment_id',params)

def upcoming(user_id,today,course_id=None):
    sql = BASE + " AND a.due_date >= %s AND a.status <> 'Completed'"
    params = (user_id,today)
    if course_id is not None:
        sql += ' AND c.course_id=%s'; params += (course_id,)
    return query(sql+' ORDER BY a.due_date,a.assignment_id',params)
