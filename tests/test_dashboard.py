"""Tests for the Dashboard's lists. They don't need the database."""
import unittest

from modules.dashboard.dashboard_service import (
    due_label, get_overdue, get_priority_tasks, get_upcoming)


def make_assignments(*days):
    """Assignments with only the column the lists need: days until due."""
    return [{'days_until_due': day} for day in days]


class DashboardLists(unittest.TestCase):

    def test_overdue_leaves_out_today(self):
        self.assertEqual(get_overdue(make_assignments(-2, -1, 0, 3)), make_assignments(-2, -1))

    def test_upcoming_is_today_plus_six_days_soonest_first(self):
        self.assertEqual(get_upcoming(make_assignments(-1, 6, 0, 7, 2)), make_assignments(0, 2, 6))

    def test_priority_tasks_keeps_the_first_five_in_order(self):
        self.assertEqual(get_priority_tasks(make_assignments(-3, 0, 2, 1, 9, 10)),
                         make_assignments(-3, 0, 2, 1, 9))

    def test_no_assignments(self):
        for get_list in (get_overdue, get_priority_tasks, get_upcoming):
            self.assertEqual(get_list([]), [])

    def test_due_label(self):
        labels = {-2: '2 days late', -1: '1 day late', 0: 'Today', 1: 'Tomorrow', 5: 'In 5 days'}
        for days, label in labels.items():
            self.assertEqual(due_label(days), label)
