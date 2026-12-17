import unittest
from datetime import date
from modules.assignments.assignments_service import SORT_KEYS,filter_assignments
from modules.calendar.calendar_service import month_bounds,period_bounds,previous_period
from modules.courses.course_status_service import validate_status_request
from modules.auth.auth_service import validate_profile,hasher

class Rules(unittest.TestCase):
    def test_year_boundary(self):
        self.assertEqual(month_bounds(2026,12),(date(2026,12,1),date(2027,1,1)))
    def test_profile(self):
        self.assertEqual(validate_profile(' A ',' B ','A@EXAMPLE.COM',4,'America/Chicago')[2],'a@example.com')
        for hours in (0,25,0.15):
            with self.assertRaises(ValueError): validate_profile('A','B','a@example.com',hours,'America/Chicago')
    def test_hash(self):
        self.assertTrue(hasher.verify(hasher.hash('example-password'),'example-password'))
    def test_calendar_periods(self):
        self.assertEqual(previous_period(date(2027,1,15),'Month'),date(2026,12,1))
        self.assertEqual(period_bounds(date(2026,12,31),'Week'),(date(2026,12,28),date(2027,1,4)))
    def test_assignment_filters(self):
        quiz={'title':'SQL Quiz','due_date':date(2026,12,18),'status':'Not Started','priority':'Low','urgency':'Urgent'}
        essay={'title':'Essay','due_date':date(2026,12,20),'status':'Completed','priority':'High','urgency':'Completed'}
        self.assertEqual(filter_assignments([quiz,essay],search='sql'),[quiz])
        self.assertEqual(filter_assignments([quiz,essay],due_from=date(2026,12,19)),[essay])
        self.assertEqual(filter_assignments([quiz,essay],status='Completed',priority=None),[essay])
        self.assertEqual(sorted([essay,quiz],key=SORT_KEYS['Recommended']),[quiz,essay])
    def test_archive_reason(self):
        self.assertEqual(validate_status_request('Archive','Other',' moved '),'moved')
        for reason,explanation in ((None,''),('Other','  '),('Course Archived by Mistake','')):
            with self.assertRaises(ValueError): validate_status_request('Archive',reason,explanation)
