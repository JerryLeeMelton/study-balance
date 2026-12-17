"""Date helpers shared by the Assignments and Calendar pages."""
from datetime import datetime
from zoneinfo import ZoneInfo


def local_today(time_zone):
    """Today's date in the student's own time zone."""
    return datetime.now(ZoneInfo(time_zone)).date()


def urgency(due_date, status, today):
    """Work out how urgent an assignment is from the days left (FR-026, BR-005, BR-008)."""
    if status == 'Completed':
        return 'Completed'
    days = (due_date - today).days
    if days < 0:
        return 'Overdue'
    if days == 0:
        return 'Critical'
    if days <= 2:
        return 'Urgent'
    if days <= 7:
        return 'Upcoming'
    return 'Normal'
