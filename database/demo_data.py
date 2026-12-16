"""Demo students whose dates move with the calendar.

Every date here is a number of days from today: 0 is today, 1 is tomorrow,
-2 is two days ago. The setup script turns them into real dates on the day it
runs, so these students always have current work to show, whenever you set up
the database.

Each student shows a different situation:
    demo@example.com      Overloaded this week, with overdue work and an archived course
    balanced@example.com  A Normal workload
    light@example.com     A Light workload
    new@example.com       A brand new account with no courses yet

Each assignment is written as:
    (title, type, due in days, estimated hours, priority, status)
"""

DEMO_STUDENTS = [
    {
        'first_name': 'Alex',
        'last_name': 'Rivera',
        'email': 'demo@example.com',
        'daily_study_capacity': 3,
        'courses': [
            {
                'course_name': 'Python Programming',
                'instructor': 'John Smith',
                'description': 'Introduction to Python',
                'color': '#2563EB',
                'status': 'Active',
                'starts': -100,
                'ends': 40,
                'assignments': [
                    ('Variables and Loops Homework', 'Homework', -30, 2, 'Medium', 'Completed'),
                    ('Functions Quiz', 'Quiz', -21, 1, 'High', 'Completed'),
                    ('Python Project', 'Project', 0, 5, 'High', 'In Progress'),
                    ('Read Chapter 5', 'Reading', 10, 1, 'Low', 'Not Started'),
                    ('Python Final Exam', 'Exam', 20, 3, 'High', 'Not Started'),
                ],
            },
            {
                'course_name': 'Database Management',
                'instructor': 'Priya Patel',
                'description': 'Designing and querying relational databases',
                'color': '#16A34A',
                'status': 'Active',
                'starts': -100,
                'ends': 40,
                'assignments': [
                    ('ER Diagram Homework', 'Homework', -25, 3, 'Medium', 'Completed'),
                    ('Normalization Worksheet', 'Homework', -2, 2, 'Medium', 'Not Started'),
                    ('SQL Homework', 'Homework', 1, 3, 'Medium', 'Not Started'),
                    ('Database Quiz', 'Quiz', 6, 3, 'Low', 'Not Started'),
                ],
            },
            {
                'course_name': 'Data Analytics',
                'instructor': 'Michael Lee',
                'description': 'Cleaning, analyzing and presenting data',
                'color': '#EA580C',
                'status': 'Active',
                'starts': -100,
                'ends': 40,
                'assignments': [
                    ('Excel Pivot Tables Homework', 'Homework', -14, 2, 'Low', 'Completed'),
                    ('Dashboard Research', 'Research', -1, 3, 'High', 'In Progress'),
                    ('Data Analytics Quiz', 'Quiz', 1, 2, 'Medium', 'Not Started'),
                    ('Final Report', 'Project', 12, 6, 'High', 'Not Started'),
                ],
            },
            {
                'course_name': 'English',
                'instructor': 'Susan Wilson',
                'description': 'Academic writing',
                'color': '#9333EA',
                'status': 'Active',
                'starts': -100,
                'ends': 40,
                'assignments': [
                    ('Grammar Quiz', 'Quiz', -10, 1, 'Low', 'Completed'),
                    ('Reading Response', 'Reading', 4, 2, 'Low', 'Not Started'),
                    ('English Essay', 'Homework', 5, 4, 'High', 'Not Started'),
                ],
            },
            {
                'course_name': 'Intro to Statistics',
                'instructor': 'Robert Davis',
                'description': 'Probability and descriptive statistics',
                'color': '#0D9488',
                'status': 'Archived',
                'starts': -200,
                'ends': -40,
                'assignments': [
                    ('Probability Homework', 'Homework', -60, 2, 'Medium', 'Completed'),
                    ('Optional Reading', 'Reading', -50, 1, 'Low', 'Not Started'),
                    ('Statistics Final Exam', 'Exam', -45, 4, 'High', 'Completed'),
                ],
            },
        ],
    },
    {
        'first_name': 'Maria',
        'last_name': 'Lopez',
        'email': 'balanced@example.com',
        'daily_study_capacity': 4,
        'courses': [
            {
                'course_name': 'SQL',
                'instructor': 'Priya Patel',
                'description': 'Writing SQL queries',
                'color': '#16A34A',
                'status': 'Active',
                'starts': -100,
                'ends': 40,
                'assignments': [
                    ('SQL Midterm', 'Exam', -20, 3, 'High', 'Completed'),
                    ('Joins Practice', 'Homework', 2, 3, 'Medium', 'In Progress'),
                    ('Subqueries Homework', 'Homework', 6, 3, 'Medium', 'Not Started'),
                    ('Indexes Reading', 'Reading', 9, 1, 'Low', 'Not Started'),
                ],
            },
            {
                'course_name': 'Statistics',
                'instructor': 'Robert Davis',
                'description': 'Statistics for data analysis',
                'color': '#0D9488',
                'status': 'Active',
                'starts': -100,
                'ends': 40,
                'assignments': [
                    ('Descriptive Statistics Quiz', 'Quiz', -12, 1, 'Medium', 'Completed'),
                    ('Hypothesis Testing Homework', 'Homework', 3, 4, 'High', 'Not Started'),
                    ('Regression Project', 'Project', 5, 6, 'High', 'Not Started'),
                ],
            },
        ],
    },
    {
        'first_name': 'Sam',
        'last_name': 'Carter',
        'email': 'light@example.com',
        'daily_study_capacity': 5,
        'courses': [
            {
                'course_name': 'Web Development',
                'instructor': 'Jennifer Clark',
                'description': 'Building websites with HTML and CSS',
                'color': '#2563EB',
                'status': 'Active',
                'starts': -100,
                'ends': 40,
                'assignments': [
                    ('Accessibility Reading', 'Reading', -7, 1, 'Low', 'Completed'),
                    ('HTML Basics Homework', 'Homework', 3, 2, 'Low', 'Not Started'),
                    ('CSS Layout Project', 'Project', 14, 6, 'Medium', 'Not Started'),
                ],
            },
        ],
    },
    {
        'first_name': 'Jordan',
        'last_name': 'Lee',
        'email': 'new@example.com',
        'daily_study_capacity': 2,
        'courses': [],
    },
]
