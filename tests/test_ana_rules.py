
# StudyBalance - Automated Business Rule Tests
# Developer: Ana
# Task #7 - Courses, Assignments and Priority
#
# Each test runs a piece of the app with sample values and checks that the answer is right.
# The tests don't use the database, so they never change any saved data.
# To run all the tests: python -m unittest discover -s tests

import unittest

from datetime import date, datetime, timedelta
from decimal import Decimal

from modules.courses.courses_service import (
    validate_course
)

from modules.assignments.assignments_service import (
    PRIORITIES,
    STATUSES
)

from modules.courses.course_status_service import (
    ARCHIVE_REASONS,
    ARCHIVE_EXPLANATION_REQUIRED,
    RESTORE_REASONS,
    RESTORE_EXPLANATION_REQUIRED,
    calculate_progress_snapshot
)

from utils.dates import urgency


# -------------------------------------------
# 1. COURSE VALIDATION
# Good course details are accepted, and bad ones are rejected.
# FR-007, FR-009
# -------------------------------------------

class CourseRules(unittest.TestCase):

    # setUp runs before each test. This gives every test a valid course to start from.
    def setUp(self):

        self.course = {
            'name': 'Python Programming',
            'instructor': 'Test Instructor',
            'description': 'Python fundamentals',
            'start_date': date(2026, 12, 1),
            'end_date': date(2027, 3, 31),
            'color': '#2563EB'
        }

    def test_valid_course(self):

        validate_course(**self.course)

    def test_missing_course_name(self):

        for name in ('', '   '):

            with self.subTest(name=name):

                self.course['name'] = name

                with self.assertRaises(ValueError):
                    validate_course(**self.course)

    def test_course_name_length(self):

        self.course['name'] = 'A' * 101

        with self.assertRaises(ValueError):
            validate_course(**self.course)

    def test_instructor_name_length(self):

        self.course['instructor'] = 'A' * 101

        with self.assertRaises(ValueError):
            validate_course(**self.course)

    def test_invalid_course_dates(self):

        self.course['end_date'] = date(2026, 11, 30)

        with self.assertRaises(ValueError):
            validate_course(**self.course)

    def test_optional_course_dates(self):

        self.course['start_date'] = None
        self.course['end_date'] = None

        validate_course(**self.course)

    def test_invalid_date_type(self):

        self.course['start_date'] = datetime(
            2026, 12, 1, 10, 0
        )

        with self.assertRaises(ValueError):
            validate_course(**self.course)

    def test_invalid_course_color(self):

        for color in ('blue', '#123', '#ZZZZZZ'):

            with self.subTest(color=color):

                self.course['color'] = color

                with self.assertRaises(ValueError):
                    validate_course(**self.course)


# -------------------------------------------
# 2. ASSIGNMENT PRIORITY AND STATUS
# Only the official priorities and statuses can be chosen.
# -------------------------------------------

class AssignmentRules(unittest.TestCase):

    def test_valid_priorities(self):

        self.assertEqual(
            set(PRIORITIES),
            {'Low', 'Medium', 'High'}
        )

    def test_valid_statuses(self):

        self.assertEqual(
            set(STATUSES),
            {'Not Started', 'In Progress', 'Completed'}
        )

    def test_invalid_priority_excluded(self):

        self.assertNotIn('Extreme', PRIORITIES)

    def test_urgency_is_not_assignment_status(self):

        self.assertNotIn('Overdue', STATUSES)
        self.assertNotIn('Urgent', STATUSES)
        self.assertNotIn('Archived', STATUSES)


# -------------------------------------------
# 3. AUTOMATIC URGENCY CLASSIFICATION
# The days left until the due date give the right urgency.
# FR-026 to FR-029
# BR-005, BR-008
# -------------------------------------------

class UrgencyRules(unittest.TestCase):

    def setUp(self):

        self.today = date(2026, 12, 16)

    def test_urgency_boundaries(self):

        # (days until due, expected urgency)
        cases = [
            (-1, 'Overdue'),
            (0, 'Critical'),
            (1, 'Urgent'),
            (2, 'Urgent'),
            (3, 'Upcoming'),
            (7, 'Upcoming'),
            (8, 'Normal')
        ]

        for offset, expected in cases:

            with self.subTest(
                offset=offset,
                expected=expected
            ):

                deadline = (
                    self.today
                    + timedelta(days=offset)
                )

                self.assertEqual(
                    urgency(
                        deadline,
                        'Not Started',
                        self.today
                    ),
                    expected
                )

    def test_in_progress_overdue(self):

        self.assertEqual(
            urgency(
                self.today - timedelta(days=1),
                'In Progress',
                self.today
            ),
            'Overdue'
        )

    def test_completed_assignment_urgency(self):

        for offset in (-10, 0, 10):

            with self.subTest(offset=offset):

                self.assertEqual(
                    urgency(
                        self.today + timedelta(days=offset),
                        'Completed',
                        self.today
                    ),
                    'Completed'
                )


# -------------------------------------------
# 4. ACADEMIC PROGRESS
# Finished and unfinished assignments are counted correctly.
# FR-011
# BR-009, BR-013
# -------------------------------------------

class ProgressRules(unittest.TestCase):

    def test_empty_course_progress(self):

        result = calculate_progress_snapshot([])

        self.assertEqual(
            result['total_assignments'], 0
        )

        self.assertEqual(
            result['completed_assignments'], 0
        )

        self.assertEqual(
            result['pending_assignments'], 0
        )

        self.assertEqual(
            result['completion_percentage'],
            Decimal('0.00')
        )

    def test_partial_course_completion(self):

        assignments = [
            {'status': 'Completed'},
            {'status': 'Completed'},
            {'status': 'In Progress'},
            {'status': 'Not Started'},
            {'status': 'Not Started'}
        ]

        result = calculate_progress_snapshot(
            assignments
        )

        self.assertEqual(
            result['total_assignments'], 5
        )

        self.assertEqual(
            result['completed_assignments'], 2
        )

        self.assertEqual(
            result['pending_assignments'], 3
        )

        self.assertEqual(
            result['completion_percentage'],
            Decimal('40.00')
        )

    def test_fully_completed_course(self):

        assignments = [
            {'status': 'Completed'},
            {'status': 'Completed'}
        ]

        result = calculate_progress_snapshot(
            assignments
        )

        self.assertEqual(
            result['pending_assignments'], 0
        )

        self.assertEqual(
            result['completion_percentage'],
            Decimal('100.00')
        )

    def test_unfinished_course(self):

        assignments = [
            {'status': 'Not Started'},
            {'status': 'In Progress'}
        ]

        result = calculate_progress_snapshot(
            assignments
        )

        self.assertEqual(
            result['pending_assignments'], 2
        )

        self.assertEqual(
            result['completion_percentage'],
            Decimal('0.00')
        )


# -------------------------------------------
# 5. COURSE ARCHIVE AND RESTORE RULES
# The lists of reasons, and which reasons need an explanation, are correct.
# FR-012, BR-013
# -------------------------------------------

class CourseStatusRules(unittest.TestCase):

    def test_archive_reasons(self):

        expected = {
            'Course Completed',
            'Course Postponed',
            'Course Canceled',
            'Student Withdrew',
            'Course Transferred or Replaced',
            'Personal Circumstances',
            'Other'
        }

        self.assertEqual(
            set(ARCHIVE_REASONS),
            expected
        )

    def test_archive_required_explanations(self):

        expected = {
            'Course Postponed',
            'Student Withdrew',
            'Course Transferred or Replaced',
            'Other'
        }

        self.assertEqual(
            set(ARCHIVE_EXPLANATION_REQUIRED),
            expected
        )

    def test_restore_reasons(self):

        expected = {
            'Course Resumed After Postponement',
            'Canceled Course Reinstated',
            'Student Re-enrolled',
            'Student Returned After Absence',
            'Course Archived by Mistake',
            'Additional Coursework Required',
            'Other'
        }

        self.assertEqual(
            set(RESTORE_REASONS),
            expected
        )

    def test_restore_required_explanations(self):

        self.assertEqual(
            set(RESTORE_EXPLANATION_REQUIRED),
            {'Other'}
        )

    def test_completed_reason_explanation_optional(self):

        self.assertNotIn(
            'Course Completed',
            ARCHIVE_EXPLANATION_REQUIRED
        )

    def test_other_requires_explanation(self):

        self.assertIn(
            'Other',
            ARCHIVE_EXPLANATION_REQUIRED
        )

        self.assertIn(
            'Other',
            RESTORE_EXPLANATION_REQUIRED
        )


# -------------------------------------------
# RUN AUTOMATED TESTS
# -------------------------------------------

if __name__ == '__main__':

    unittest.main(verbosity=2)
