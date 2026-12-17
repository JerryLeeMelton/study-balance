"""Build the StudyBalance database from scratch and fill it with sample data.

Run from the project folder, with the virtual environment active:

    python -m database.setup_database

What it does:
    1. Deletes the studybalance database if it exists. Everything in it is erased,
       including accounts you registered in the app.
    2. Creates the database again with the tables and views in database/schema.sql.
    3. Loads the sample students from the CSV files in the data/ folder.
    4. Adds the demo students from database/demo_data.py, with dates relative to today.

Run it again any time you want a fresh copy of the sample data.
"""
import csv
from datetime import date, datetime, time, timedelta
from pathlib import Path

import mysql.connector
from argon2 import PasswordHasher

from database.connection import DB_NAME, connect
from database.demo_data import DEMO_STUDENTS

DATABASE_FOLDER = Path(__file__).resolve().parent
DATA_FOLDER = DATABASE_FOLDER.parent / 'data'

# Every sample and demo student gets this password, so anyone can log in as them.
SAMPLE_PASSWORD = 'password123'
SAMPLE_TIME_ZONE = 'America/Chicago'

# The CSV uses "Pending"; the database uses "Not Started".
STATUS_RENAMES = {'Pending': 'Not Started'}

# The CSV has a "Presentation" type, which isn't on the official list of types.
TYPE_RENAMES = {'Presentation': 'Other'}


def run_sql_file(cur, path):
    """Run every statement in a .sql file, one at a time."""
    text = path.read_text(encoding='utf-8')
    # Remove comment lines, then split the rest into statements at each semicolon.
    lines = [line for line in text.splitlines() if not line.strip().startswith('--')]
    for statement in '\n'.join(lines).split(';'):
        if statement.strip():
            cur.execute(statement)


def insert_rows(cur, table, rows):
    """Insert a list of dictionaries. Each dictionary key is a column name."""
    columns = list(rows[0])
    sql = (f'INSERT INTO {table} ({", ".join(columns)}) '
           f'VALUES ({", ".join(["%s"] * len(columns))})')
    cur.executemany(sql, [tuple(row[column] for column in columns) for row in rows])


def read_csv(filename):
    """Return the rows of a CSV in data/ as dictionaries. Empty cells become None (NULL)."""
    with open(DATA_FOLDER / filename, newline='', encoding='utf-8-sig') as f:
        return [{column: (value if value != '' else None) for column, value in row.items()}
                for row in csv.DictReader(f)]


def create_database(cur):
    """Erase the old database, if there is one, and create a new one with empty tables."""
    cur.execute(f'DROP DATABASE IF EXISTS `{DB_NAME}`')
    cur.execute(f'CREATE DATABASE `{DB_NAME}` CHARACTER SET utf8mb4')
    cur.execute(f'USE `{DB_NAME}`')
    run_sql_file(cur, DATABASE_FOLDER / 'schema.sql')


def official_type_ids(cur):
    """Return the official assignment types as {name: type_id}."""
    cur.execute('SELECT name, type_id FROM assignment_types')
    return dict(cur.fetchall())


def load_csv_data(cur, password_hash):
    """Load the sample students, courses and assignments. Returns the number of students."""
    users = read_csv('users.csv')
    courses = read_csv('courses.csv')
    assignments = read_csv('assignments.csv')

    # The CSV hashes use a different format from the app, so replace them.
    for user in users:
        user['password_hash'] = password_hash

    # The CSV numbers its types differently from schema.sql, so match them by name.
    csv_type_names = {row['type_id']: row['name'] for row in read_csv('assignment_types.csv')}
    type_ids = official_type_ids(cur)
    for assignment in assignments:
        name = csv_type_names[assignment['type_id']]
        assignment['type_id'] = type_ids[TYPE_RENAMES.get(name, name)]
        assignment['status'] = STATUS_RENAMES.get(assignment['status'], assignment['status'])
        assignment['due_date'] = assignment['due_date'][:10]  # '2026-09-21 23:59:00' -> '2026-09-21'

    # Parents first: a course needs its user, and an assignment needs its course.
    insert_rows(cur, 'users', users)
    insert_rows(cur, 'courses', courses)
    insert_rows(cur, 'assignments', assignments)
    return len(users)


def add_demo_students(cur, password_hash):
    """Add the students in demo_data.py, with their courses and assignments."""
    today = date.today()
    type_ids = official_type_ids(cur)

    # These turn "days from today" into a real date, and into 9:00 AM on that date.
    def day(offset):
        return today + timedelta(days=offset)

    def morning(offset):
        return datetime.combine(day(offset), time(9, 0))

    for student in DEMO_STUDENTS:
        cur.execute(
            'INSERT INTO users (first_name, last_name, email, password_hash, daily_study_capacity, '
            'time_zone, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s)',
            (student['first_name'], student['last_name'], student['email'], password_hash,
             student['daily_study_capacity'], SAMPLE_TIME_ZONE, morning(-200)))
        user_id = cur.lastrowid

        for course in student['courses']:
            archived_at = morning(course['ends']) if course['status'] == 'Archived' else None
            cur.execute(
                'INSERT INTO courses (user_id, course_name, instructor, description, start_date, '
                'end_date, color, status, archived_at, created_at) '
                'VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)',
                (user_id, course['course_name'], course['instructor'], course['description'],
                 day(course['starts']), day(course['ends']), course['color'], course['status'],
                 archived_at, morning(course['starts'])))
            course_id = cur.lastrowid

            for title, type_name, due, hours, priority, status in course['assignments']:
                # Completed work is marked as finished the evening before it was due.
                completed_at = (datetime.combine(day(due - 1), time(20, 0))
                                if status == 'Completed' else None)
                cur.execute(
                    'INSERT INTO assignments (course_id, type_id, title, due_date, estimated_hours, '
                    'priority, status, completed_at, created_at) '
                    'VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)',
                    (course_id, type_ids[type_name], title, day(due), hours, priority, status,
                     completed_at, morning(course['starts'])))


def main():
    """Ask for confirmation, then rebuild the database and fill it."""
    print(f'This will ERASE the "{DB_NAME}" database, including any accounts registered in the app,')
    print('and rebuild it with the sample data.')
    if input('Continue? (y/n) ').strip().lower() != 'y':
        raise SystemExit('Cancelled. Nothing was changed.')

    # Connect to MySQL, and explain how to fix the most common problems if that fails.
    try:
        conn = connect(database=None)
    except KeyError:
        raise SystemExit('No database settings found. Copy .env.example to .env and fill it in.')
    except mysql.connector.Error as error:
        raise SystemExit(f'Could not connect to MySQL: {error}\n'
                         'Check that MySQL is running and that the settings in .env are correct.')

    try:
        cur = conn.cursor()
        print('Creating the database, tables and views...')
        create_database(cur)

        # The database stores a scrambled version (a "hash") of a password, never the password.
        password_hash = PasswordHasher().hash(SAMPLE_PASSWORD)
        print('Loading the sample students from data/...')
        sample_count = load_csv_data(cur, password_hash)
        print('Adding the demo students...')
        add_demo_students(cur, password_hash)
        conn.commit()
    finally:
        conn.close()

    print()
    print('Done. The database is ready.')
    print(f'Log in as demo@example.com, or any of the {sample_count} sample students '
          '(user001@example.com to user050@example.com).')
    print(f'Every account uses the password: {SAMPLE_PASSWORD}')


if __name__ == '__main__':
    main()
