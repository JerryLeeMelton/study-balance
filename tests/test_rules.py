import unittest
from datetime import date,timedelta
from modules.calendar.calendar_service import urgency,month_bounds
from modules.auth.auth_service import validate_profile,hasher

class Rules(unittest.TestCase):
    def test_urgency(self):
        today=date(2026,12,13)
        for offset,expected in [(-1,'Overdue'),(0,'Critical'),(1,'Urgent'),(2,'Urgent'),(3,'Upcoming'),(7,'Upcoming'),(8,'Normal')]:
            self.assertEqual(urgency(today+timedelta(days=offset),'Not Started',today),expected)
        self.assertEqual(urgency(today-timedelta(days=1),'Completed',today),'Completed')
    def test_year_boundary(self):
        self.assertEqual(month_bounds(2026,12),(date(2026,12,1),date(2027,1,1)))
    def test_profile(self):
        self.assertEqual(validate_profile(' A ',' B ','A@EXAMPLE.COM',4,'America/Chicago')[2],'a@example.com')
        for hours in (0,25,0.15):
            with self.assertRaises(ValueError): validate_profile('A','B','a@example.com',hours,'America/Chicago')
    def test_hash(self):
        self.assertTrue(hasher.verify(hasher.hash('example-password'),'example-password'))
